# Presentación final · OWASP Juice Shop

De 5 a 7 minutos por equipo: revisión final de seguridad y demo en una sola.

## 1. La app y su arquitectura (1 minuto)

OWASP Juice Shop es una tienda en línea de jugos, vulnerable a propósito para entrenamiento. Tiene un backend en Node.js con TypeScript y Express que expone una API REST (`/api/<Modelo>` y `/rest/<función>`) y un frontend Angular de una sola página. Los datos viven en SQLite (usuarios, canastas, pedidos, tarjetas, feedback) y las reseñas en MarsDB, una base NoSQL en memoria. Roles: visitante, cliente, deluxe, contabilidad y administración.

DFD (`seguridad/fase-2/dfd.drawio.svg`): Usuario (navegador) → solicitud HTTP → OWASP Juice Shop → consulta → base de datos.

Fronteras de confianza:

- **Cliente/servidor.** Todo lo que llega en la solicitud lo controla el atacante: el id de la canasta, el `UserId` de un comentario, el parámetro `fields` de `whoami` y el token JWT. Ahí nacen casi todos nuestros casos de abuso.
- **Servidor/base de datos.** El servidor decide qué datos consulta y cuáles devuelve; si no filtra por dueño o por campo, la base entrega datos ajenos o sensibles.

## 2. Los tres riesgos más altos (1 minuto)

Tomados de `seguridad/fase-2/matriz-riesgos.md`. R-05 es el único con riesgo 9; entre los empatados en 6 elegimos los de impacto 3.

| Riesgo | P × I | Caso de abuso | Requerimiento | Estado al cierre |
|:---|:---|:---|:---|:---|
| R-05 Exposición de hashes MD5 de contraseñas | 3 × 3 = 9 | #7 | #11 No usar MD5 para contraseñas | La exposición del campo password en `whoami` quedó corregida (#30); el almacenamiento en MD5 sigue pendiente |
| R-01 Cambio de contraseña sin validar la actual | 2 × 3 = 6 | #3 | #8 Exigir la contraseña actual | Corregido (#28) |
| R-04 Uso de privilegios revocados con un JWT antiguo | 2 × 3 = 6 | #6 | #10 Restringir pedidos a permisos vigentes de accounting | Pendiente: las librerías JWT vulnerables (#24, #25) quedaron aceptadas temporalmente en la línea base |

## 3. Qué encontró cada técnica (2 minutos)

| Debilidad | CWE | ARA o casos de abuso | SAST | SCA | Secretos | DAST | Prueba |
|:---|:---|:---|:---|:---|:---|:---|:---|
| Cambio de contraseña sin la actual (#28, corregida) | CWE-620 | Sí (#3, R-01) | No | No | No | No | Sí (caso #3) |
| Canasta ajena cambiando el id (#29, corregida) | CWE-639 | Sí (#5, R-03) | No | No | No | No | Sí (caso #5) |
| Campo password en `/rest/user/whoami` (#30, corregida) | CWE-201 | Sí (#7, R-05) | No | No | No | No | Sí (caso #7) |
| Autoría falsa de comentarios (#31) | CWE-915 | Sí (#12, R-06) | No | No | No | No | No (revisión manual) |
| jsonwebtoken 0.4.0: verificación de JWT evadible (#24, #37) | CWE-20, CWE-347 | Parcial (#6, R-04) | No | Sí (Dependabot y Trivy) | No | No | No |
| express-jwt 0.1.3: evasión de autorización (#25, #40) | CWE-285, CWE-863 | Parcial (#6, R-04) | No | Sí (Dependabot y Trivy) | No | No | No |
| jws 0.2.6: tokens forjables y firma HS256 mal verificada (#38) | CWE-347 | No | No | Sí (Trivy) | No | No | No |
| base64url 0.0.6: lectura fuera de límites (#39) | CWE-125 | No | No | Sí (Trivy) | No | No | No |
| crypto-js 3.3.0: PBKDF2 débil y poca entropía (#41) | CWE-916 | No | No | Sí (Trivy) | No | No | No |
| marsdb 0.6.11: inyección de comandos, sin parche (#42) | CWE-77 | No | No | Sí (Trivy) | No | No | No |
| sanitize-html 1.4.2: ReDoS (#43) | CWE-1333 | No | No | Sí (Trivy) | No | No | No |
| lodash 2.4.2: contaminación de prototipos e inyección por plantillas (#44) | CWE-1321 | No | No | Sí (Trivy) | No | No | No |
| moment 2.0.0: ReDoS y recorrido de rutas (#45) | CWE-1333 | No | No | Sí (Trivy) | No | No | No |
| minimatch 3.0.5: denegación de servicio con patrones glob (#46) | CWE-1333 | No | No | Sí (Trivy) | No | No | No |
| http-cache-semantics 3.8.1: ReDoS (#47) | CWE-1333 | No | No | Sí (Trivy) | No | No | No |
| decode-uri-component 0.2.2: denegación de servicio (#48) | CWE-400 | No | No | Sí (Trivy) | No | No | No |
| tar 6.2.1: sobrescritura de archivos y recorrido de rutas (#49) | CWE-22 | No | No | Sí (Trivy) | No | No | No |
| decompress 4.2.1: lectura y escritura arbitraria, sin parche (#50) | CWE-22 | No | No | Sí (Trivy) | No | No | No |
| OpenSSL (libssl3t64) de la imagen base: denegación de servicio en QUIC (#51) | CWE-400 | No | No | Sí (Trivy, capa del SO) | No | No | No |
| Llave privada RSA en el código (#52) | CWE-798 | No | No | No | Sí (Trivy en la imagen) | No | No |

Lección: ninguna técnica detectó todo. Las cuatro debilidades de lógica y autorización (#28 a #31) solo aparecieron en el análisis de riesgo, los casos de abuso, las pruebas y la revisión manual. Semgrep corrió nuestra regla propia, pero no detectó #31 porque el feedback se crea por la API genérica y no con `FeedbackModel.create`. ZAP revisó 95 URLs y reportó 7 advertencias y 0 fallos, ninguna sobre nuestros casos. Las dependencias solo las vieron Dependabot y Trivy, y la llave privada solo apareció al escanear la imagen: Gitleaks no la reportó porque revisa solo los commits nuevos de cada PR.

## 4. Demo del gate (2 minutos)

1. **Release firmado.** El release `v1.0.0` publica la imagen `ghcr.io/manfredazofeifa/sdlc-juice-shop-equipo-2@sha256:9d74229f883383f886abfbf799f434d71b8bdff3ea608cd696b49a829895b821` con el SBOM `sbom.cdx.json` adjunto.
2. **Verificación de la attestation y la firma.**

   ```bash
   gh attestation verify oci://ghcr.io/manfredazofeifa/sdlc-juice-shop-equipo-2@sha256:9d74229f883383f886abfbf799f434d71b8bdff3ea608cd696b49a829895b821 -R ManfredAzofeifa/sdlc-juice-shop-equipo-2
   cosign verify ghcr.io/manfredazofeifa/sdlc-juice-shop-equipo-2@sha256:9d74229f883383f886abfbf799f434d71b8bdff3ea608cd696b49a829895b821 \
     --certificate-identity-regexp '^https://github.com/ManfredAzofeifa/sdlc-juice-shop-equipo-2/.github/workflows/fase5-release.yml@refs/tags/v' \
     --certificate-oidc-issuer https://token.actions.githubusercontent.com
   ```

   La attestation dice dónde y cómo se construyó la imagen; la firma dice quién la firmó. Ninguna prueba que sea segura: eso lo indica el gate.
3. **El gate bloqueando.** La primera corrida de `fase5-release.yml` falló en el gate de Trivy: 34 vulnerabilidades altas y críticas y 1 secreto. Pasó en la segunda, después de registrar un hallazgo por paquete (#37 a #52) y la línea base justificada (PR #53). El gate también exige que las 3 pruebas `corregida` pasen contra la imagen publicada.
4. **Un PR que el gate bloqueó.** El PR #54 agrega lodash 4.17.20 y quedó bloqueado por el check «Dependencias nuevas con Dependency Review», obligatorio en el ruleset «main protegida».

## 5. Lo que queda pendiente (1 minuto)

Riesgos aceptados en la línea base (`seguridad/fase-5/.trivyignore.yaml`, vencen el 2027-02-27): 34 vulnerabilidades en 15 paquetes y la llave privada RSA. Los más delicados son jsonwebtoken y express-jwt (#24 y #25 siguen con decisión «Corregir»), marsdb y decompress, que no tienen parche, y el OpenSSL de la imagen base, que Debian 13 todavía no corrige.

Con una semana más:

- Actualizar jsonwebtoken a 9.x y express-jwt a una versión corregida, cerrar #24 y #25 y quitar sus 7 excepciones de la línea base.
- Corregir #31: tomar la autoría del comentario del token, no de la solicitud.
- Migrar las contraseñas de MD5 a un algoritmo lento con sal, como bcrypt o Argon2 (#7, #11).
- Hacer el pipeline más estricto: construir con `load: true`, escanear localmente y publicar la imagen solo si pasa el gate. Hoy se publica antes del escaneo.
- Sacar la llave privada del código y cargarla desde un secreto del entorno.
