# Correo y Newsletter — Asociación Lebeche

> **Estado actual (diciembre 2026):** El correo de la asociación (`monderas@corrientelebeche.es`, alojado en **Hostalia**) se gestiona desde **Nextcloud Mail** (`https://nube.corrientelebeche.es`) y apps IMAP/SMTP. El antiguo contenedor de **Roundcube**, su base de datos `roundcube` y los subdominios `webmail.`/`correo.` fueron **retirados y limpiados definitivamente**.

## Arquitectura vigente

- **Proveedor de correo (MX / buzones):** Hostalia (`mx.corrientelebeche.es`).
- **Acceso IMAP/SMTP (clientes y Nextcloud Mail):**
  - IMAP: `imap.dominioabsoluto.net:993` (SSL/TLS)
  - SMTP: `smtp.dominioabsoluto.net:587` (STARTTLS)
  - *(Usar siempre los hostnames `*.dominioabsoluto.net` del proveedor por coincidencia del certificado TLS).*
- **Webmail oficial:** App **Correo (Mail)** integrada en Nextcloud (`https://nube.corrientelebeche.es`), aprovisionada automáticamente para el grupo `Monderas` mediante `mail-provision.sh`.

## Ficheros del repositorio

- `newsletter/` — Boletín de socias autohospedado (`/volume1/web/newsletter/` → `https://www.corrientelebeche.es/newsletter/`) con envío CLI (`enviar.php`) y baja en un clic (`baja.php`, RFC 8058).
- `scripts/limpiar-dmarc.py` — Script de limpieza de informes DMARC agregados en el buzón (modo simulación por defecto).
- `GUIA_CLIENTES_CORREO.md` — Guía de configuración del correo en clientes móviles/escritorio.
- `DIAGNOSTICO_ENTREGABILIDAD.md` — Diagnóstico y plan de entregabilidad SPF/DKIM/DMARC.
- `TEMPLATE_CORREO_CALENTAMIENTO.md` y `TICKET_HOSTALIA.txt` — Material auxiliar de reputación SMTP.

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

