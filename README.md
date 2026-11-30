# Correo — webmail de Lebeche (Roundcube en Docker)

> Estado (2026-11-10): ⏸️ **RETIRADO** — sustituido por **Nextcloud Mail** (`https://nube.corrientelebeche.es`).
> El contenedor Roundcube quedó **parado** (`restart no`; imagen y datos conservados para rollback)
> y la regla de proxy inverso «Mail Hostalia» fue **eliminada** de DSM. La cuenta
> `monderas@corrientelebeche.es` está configurada directamente en la app **Correo** de Nextcloud
> (IMAP `imap.dominioabsoluto.net:993` SSL · SMTP `smtp.dominioabsoluto.net:587` TLS).
> Rollback: `docker update --restart unless-stopped roundcube && docker start roundcube`
> + recrear la regla de proxy (ver `DEPLOY_ROUNDCUBE.md`).
>
> Estado anterior (2026-09-16): ✅ funcionando — Roundcube desplegado en el NAS vía Docker
> (Container Manager). Era solo la **interfaz web**: los buzones y el MX siguen en **Hostalia**.
> Se publicaba en `https://webmail.corrientelebeche.es/` y `https://correo.corrientelebeche.es/`.


## Arquitectura

- **Contenedor:** `roundcube/roundcubemail:latest` (Apache + PHP 8.4, arm64).
- **Base de datos:** MariaDB 10 del NAS (puerto 3307), base `roundcube`.
- **IMAP/SMTP:** `ssl://imap.dominioabsoluto.net:993` / `tls://smtp.dominioabsoluto.net:587`
  (⚠️ hay que usar los hostnames del **proveedor**, no `…corrientelebeche.es`: el certificado TLS
  del servidor es para `*.dominioabsoluto.net`. El puerto 465 está cerrado → 587 + STARTTLS).
- **Publicación:** subdominios `webmail` y `correo` → Reverse Proxy de DSM → `localhost:8090`.
- **Volúmenes:** `/volume1/stacks/roundcube/{html,config,temp}`.
- **Contactos:** 66 importados desde Synology Contacts (PostgreSQL `synocontacts` → vCard → Roundcube).

## Ficheros del repo

- `docker/compose.yaml` — stack de Roundcube (secretos en `.env`, no versionado).
- `docker/.env.example` — plantilla de variables secretas.
- `DEPLOY_ROUNDCUBE.md` — guía completa de despliegue y operación.
- `GUIA_CLIENTES_CORREO.md` — cómo configurar el correo en móvil/escritorio y usar el webmail.
- `DIAGNOSTICO_ENTREGABILIDAD.md` — diagnóstico del SPAM (2026-09-22) y plan de entregabilidad.
- `TEMPLATE_CORREO_CALENTAMIENTO.md` — plantilla de calentamiento de reputación.
- `TICKET_HOSTALIA.txt` — borrador de ticket a Hostalia.
- `newsletter/` — boletín de socias autohospedado con baja en un clic.
- `scripts/limpiar-dmarc.py` — limpieza de informes DMARC del buzón (simulación por defecto).

## DNS (Cloudflare)

- `CNAME webmail → tu-servidor-ddns.ejemplo.com` 🟠 **Proxied**.
- `CNAME correo → tu-servidor-ddns.ejemplo.com` 🟠 **Proxied**.

## Reverse Proxy (DSM)

`Panel de control → Portal de inicio de sesión → Avanzado → Proxy inverso` (una regla por subdominio):

- **Origen:** `HTTPS` · `webmail.corrientelebeche.es` · `443`  ← ⚠️ protocolo **HTTPS** (si queda en HTTP, DSM da "puerto en uso")
- **Origen:** `HTTPS` · `correo.corrientelebeche.es` · `443`
- **Destino:** `HTTP` · `localhost` · `8090`
- **Certificado:** asignar **`Cloudflare Origin`** a cada regla (si no, Cloudflare en `Full (strict)` da **Error 526**).

## Autenticación de correo (SPF / DKIM / DMARC) — ✅ configurado

- **SPF:** `v=spf1 redirect=spf.dominioabsoluto.net` (Hostalia).
- **DKIM:** `domabs._domainkey` → TXT con la clave pública de Hostalia (selector de "Dominio Absoluto"). ⚠️ Clave actual de **1024 bits** (pendiente rotar a 2048).
- **DMARC:** `_dmarc` → `v=DMARC1; p=none; fo=1; adkim=s; aspf=s`.
  - Empezar en `p=none` (monitorizar) y subir a `quarantine`/`reject` cuando todo alinee.
  - **26-11-2026:** eliminado `rua=mailto:monderas@corrientelebeche.es` para que los informes DMARC agregados (Google, Zoho, Topsec…) no lleguen al buzón de Monderas. Para reactivar la monitorización, volver a añadir `rua=mailto:monderas@corrientelebeche.es` (o una dirección dedicada, p. ej. `dmarc@corrientelebeche.es`). Limpieza de los informes acumulados: `scripts/limpiar-dmarc.py`.

> ✅ **Verificado 2026-09-22**: la autenticación (SPF/DKIM/DMARC) está en `pass`
> en Gmail; el SPAM se debe a la reputación del pool saliente de acens. Ver
> [`DIAGNOSTICO_ENTREGABILIDAD.md`](DIAGNOSTICO_ENTREGABILIDAD.md).

## Newsletter (boletín de socias) — ✅ desplegado

Boletín autohospedado con **baja en un clic** (`List-Unsubscribe` + `List-Unsubscribe-Post`,
RFC 8058), enviado por el SMTP de Hostalia. Desplegado en `/volume1/web/newsletter/`
→ `https://www.corrientelebeche.es/newsletter/`.

- Envío (SSH): `php /volume1/web/newsletter/enviar.php "Asunto" mensaje.html`
- Endpoint de baja: `https://www.corrientelebeche.es/newsletter/baja.php`
- Detalle, despliegue y avisos de entregabilidad: [`newsletter/README.md`](newsletter/README.md).

> 🔐 No subir credenciales ni configuraciones sensibles a este repo (`.env` está en `.gitignore`).


## Herramientas

- [Roundcube](https://roundcube.net/) — webmail.
- [Docker](https://www.docker.com/) — contenedores.
- [MariaDB](https://mariadb.org/) — base de datos.
- [Apache HTTP Server](https://httpd.apache.org/) y [PHP](https://www.php.net/) — servidor web.
- [Cloudflare](https://www.cloudflare.com/) — DNS y proxy.
- [Synology DSM](https://www.synology.com/dsm) — reverse proxy y alojamiento.

