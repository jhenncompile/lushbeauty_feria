# Operación

- `respaldar.sh [carpeta]`: vuelca la base a `respaldos/` (ignorada por git). Contiene datos del salón: guárdelo cifrado y fuera de este equipo.
- `probar_restauracion.sh archivo.dump`: restaura en una base desechable y compara triggers, políticas RLS, restricciones, vistas y filas por tabla; además comprueba que la RLS filtra y que la bitácora no se borra. Ejecútelo justo después del respaldo (si hubo escrituras, las filas no coincidirán).
- Para recuperar de verdad: crear la base vacía con el mismo dueño y `pg_restore -U postgres -d <base> --exit-on-error`. El rol de la aplicación debe existir antes (lo crea `Backend/lushbeauty/docker/postgres-init.sh`).
