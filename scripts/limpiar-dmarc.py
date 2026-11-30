#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
limpiar-dmarc.py — Limpia los informes DMARC agregados del buzón de Monderas.

Los informes DMARC (asunto "Report domain: corrientelebeche.es Submitter: ...")
los envían a diario Google, Microsoft, Yahoo, etc. a la dirección `rua=` del
registro DMARC del dominio. Este script localiza esos mensajes en INBOX y,
si se le indica, los mueve a la carpeta Papelera o los borra definitivamente.

Uso (PowerShell):

    $env:MAIL_PASSWORD = '<contraseña del buzón>'
    python limpiar-dmarc.py                # simulación (no toca nada)
    python limpiar-dmarc.py --delete       # mueve a Papelera y borra de INBOX
    python limpiar-dmarc.py --purge-trash  # borra también las copias de Papelera

No usa dependencias externas: solo biblioteca estándar (imaplib, email).
La contraseña se lee de la variable de entorno MAIL_PASSWORD y nunca se
guarda ni se muestra.
"""
from __future__ import annotations

import argparse
import imaplib
import os
import sys
from email.header import decode_header, make_header
from email.parser import BytesParser
from email.utils import parsedate_to_datetime

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

IMAP_HOST = "imap.dominioabsoluto.net"
IMAP_PORT = 993
IMAP_USER = "monderas@corrientelebeche.es"
SUBJECT_FILTER = "Report domain: corrientelebeche.es"
TRASH_FOLDER = "Papelera"


def get_password() -> str:
    password = os.environ.get("MAIL_PASSWORD", "")
    if not password:
        sys.exit(
            "ERROR: define la variable de entorno MAIL_PASSWORD con la contraseña del buzón."
        )
    return password


def connect() -> imaplib.IMAP4_SSL:
    mail = imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT)
    mail.login(IMAP_USER, get_password())
    return mail


def decode_header_value(value: str | None) -> str:
    try:
        return str(make_header(decode_header(value or "")))
    except Exception:
        return value or ""


def search_reports(mail: imaplib.IMAP4_SSL, folder: str, readonly: bool) -> list[int]:
    typ, _ = mail.select(folder, readonly=readonly)
    if typ != "OK":
        sys.exit(f"ERROR: no se pudo seleccionar la carpeta {folder!r}.")
    typ, data = mail.search(None, f'(SUBJECT "{SUBJECT_FILTER}")')
    if typ != "OK":
        sys.exit(f"ERROR: la búsqueda IMAP falló en {folder!r}.")
    if not data or not data[0]:
        return []
    return [int(uid) for uid in data[0].split()]


def fetch_samples(mail: imaplib.IMAP4_SSL, uids: list[int], limit: int = 5):
    uid_set = ",".join(str(uid) for uid in uids[:limit])
    typ, data = mail.uid("FETCH", uid_set, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
    if typ != "OK":
        return []
    messages = []
    for item in data:
        if isinstance(item, tuple):
            messages.append(BytesParser().parsebytes(item[1]))
    return messages


def uid_expunge(mail: imaplib.IMAP4_SSL, uids: list[int]):
    uid_set = ",".join(str(uid) for uid in uids)
    try:
        # UID EXPUNGE (el servidor anuncia UIDPLUS): expulsa solo estos mensajes
        return mail.uid("EXPUNGE", uid_set)
    except imaplib.IMAP4.error:
        # Fallback: expulsa todo lo marcado como borrado en la carpeta actual
        return mail.expunge()


def move_to_trash(mail: imaplib.IMAP4_SSL, uids: list[int]) -> bool:
    uid_set = ",".join(str(uid) for uid in uids)
    typ, data = mail.uid("COPY", uid_set, TRASH_FOLDER)
    if typ != "OK":
        print(f"AVISO: no se pudo copiar a {TRASH_FOLDER!r}: {data}")
        return False
    typ, data = mail.uid("STORE", uid_set, "+FLAGS.SILENT", r"(\Deleted)")
    if typ != "OK":
        print(f"AVISO: no se pudo marcar como borrado: {data}")
        return False
    typ, data = uid_expunge(mail, uids)
    if typ != "OK":
        print(f"AVISO: no se pudo expulsar de INBOX: {data}")
        return False
    return True


def purge_trash(mail: imaplib.IMAP4_SSL) -> int:
    uids = search_reports(mail, TRASH_FOLDER, readonly=False)
    if not uids:
        return 0
    uid_set = ",".join(str(uid) for uid in uids)
    mail.uid("STORE", uid_set, "+FLAGS.SILENT", r"(\Deleted)")
    typ, data = uid_expunge(mail, uids)
    if typ != "OK":
        print(f"AVISO: no se pudo borrar de {TRASH_FOLDER!r}: {data}")
        return 0
    return len(uids)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Limpia los informes DMARC agregados del buzón de Monderas."
    )
    parser.add_argument(
        "--delete",
        action="store_true",
        help="mueve los informes a Papelera y los borra de INBOX",
    )
    parser.add_argument(
        "--purge-trash",
        action="store_true",
        help="borra definitivamente también las copias de Papelera",
    )
    args = parser.parse_args()

    mail = connect()
    try:
        uids = search_reports(mail, "INBOX", readonly=not args.delete)
        print(f"Informes DMARC en INBOX: {len(uids)}")
        if not uids:
            print("No hay nada que hacer.")
            return

        samples = fetch_samples(mail, uids)
        for msg in samples:
            date = msg.get("Date", "")
            try:
                date = str(parsedate_to_datetime(date))[:19] if date else ""
            except Exception:
                pass
            print(
                f"  - {date} | {decode_header_value(msg.get('From', ''))} | "
                f"{decode_header_value(msg.get('Subject', ''))[:80]}"
            )
        if len(uids) > len(samples):
            print(f"  ... y {len(uids) - len(samples)} más.")

        if not args.delete:
            print("\nSIMULACIÓN: no se ha borrado nada. Usa --delete para borrar.")
            return

        if not move_to_trash(mail, uids):
            sys.exit("ERROR: el borrado no se completó. Revisa antes de reintentar.")

        print(f"OK: {len(uids)} informes movidos a {TRASH_FOLDER!r} y borrados de INBOX.")

        if args.purge_trash:
            purged = purge_trash(mail)
            print(f"OK: {purged} informes borrados definitivamente de {TRASH_FOLDER!r}.")

        remaining = search_reports(mail, "INBOX", readonly=True)
        print(f"Verificación: quedan {len(remaining)} informes en INBOX.")
    finally:
        try:
            mail.logout()
        except Exception:
            pass


if __name__ == "__main__":
    main()

