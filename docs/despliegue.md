# Despliegue en un servidor con dominio

Requisitos: un servidor Linux con Docker y Docker Compose, y un dominio cuyo registro A (y AAAA si usa IPv6) apunte a la IP del servidor. Los puertos 80 y 443 deben estar abiertos.

## 1. Configurar
```
cp .env.prod.example .env.prod
```
Rellene `DOMINIO`, `DJANGO_SECRET_KEY`, `POSTGRES_SUPERUSER_PASSWORD` y `POSTGRES_PASSWORD` con valores largos y aleatorios (`python3 -c "import secrets; print(secrets.token_urlsafe(50))"`). `.env.prod` no se sube a git.

## 2. Levantar
```
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```
Caddy pide el certificado HTTPS solo la primera vez que alguien abre el dominio. La API migra la base al arrancar.

## 3. Crear la primera cuenta
```
docker compose -f docker-compose.prod.yml --env-file .env.prod exec api \
  python manage.py crear_cuenta --salon "Lush Beauty" --nombre "Nombre" --email correo@ejemplo.com
```
Pide la clave por teclado (mínimo 10 caracteres) o la toma de `LUSH_CLAVE`. Para agregar más usuarias use `--salon-id <id>` y `--rol ESPECIALISTA|LECTOR`.

Con `LUSH_ENTORNO=demo` (datos ficticios) puede usar `seed_demo` solo si `DJANGO_DEBUG=true`; en producción real no hace falta ni se permite.

## 4. Avisos con n8n (opcional)
Defina `N8N_WEBHOOK_URL` y `N8N_WEBHOOK_SECRET` en `.env.prod` y levante con `--profile avisos`.

## 5. Respaldos
`scripts/respaldar.sh` usa el compose de desarrollo; en producción ejecute `pg_dump` dentro del servicio `db` de `docker-compose.prod.yml` y guarde el archivo cifrado fuera del servidor.

## Seguridad incluida
- Solo Caddy publica puertos; API y base quedan en la red interna.
- Máximo 10 intentos de ingreso por minuto por dirección (`LOGIN_RATE`).
- La IP registrada en auditoría es la que vio Caddy, no la que declare el cliente.
- Cabeceras de seguridad y HSTS.

## Pendiente de verificar en un servidor real
El certificado automático, el comportamiento tras un reinicio del servidor y la instalación de la PWA desde el dominio.
