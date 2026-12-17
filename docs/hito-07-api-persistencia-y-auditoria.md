# Hito 7. Crear la API, la persistencia y la auditoría

**Depende de:** hitos 2 y 6 · **MVP:** sí

## Objetivo

Conectar la interfaz con el motor de verificación y dejar constancia de todo: qué propuso el sistema, con qué datos y qué decidió la persona.

## Puntos del hito

### 7.1 Cerrar el contrato de la API

| Método y ruta | Función |
|---|---|
| `POST /api/fact-checks` | Recibe un texto y devuelve un identificador |
| `GET /api/fact-checks/{id}` | Estado y fichas |
| `GET /api/fact-checks/{id}/events` | Progreso en tiempo real (SSE) |
| `POST /api/fact-checks/{id}/cancel` | Detiene el trabajo |
| `POST /api/reports/{id}/decisions` | Guarda la decisión del periodista |
| `GET /api/fact-checks` | Historial *(extra)* |
| `GET /api/reports/{id}/export` | Markdown o ClaimReview, solo con decisión humana *(extra)* |

El contrato OpenAPI se cierra al empezar el hito. Con él se genera el cliente TypeScript y arranca el hito 8 con respuestas simuladas.

### 7.2 Diseñar la base de datos

```
user ──< fact_check ──< claim ──1 proposal ──< citation >── evidence
                          │
                          └──< human_decision

audit_event   (solo se añade, nunca se modifica)
```

- `proposal` no cambia una vez creada.
- `human_decision` acumula versiones. Rectificar crea una nueva y conserva la anterior.
- `evidence` guarda la copia del dato y su huella.

### 7.3 Registrar la decisión humana

Opciones: **aceptar**, **corregir** (otro veredicto, con motivo obligatorio) o **descartar** (la afirmación no procede). Queda guardado quién, cuándo y sobre qué versión de la propuesta.

### 7.4 Enviar el progreso en tiempo real

Los eventos se guardan numerados antes de enviarse. Si se corta la conexión, el navegador indica el último que recibió (`Last-Event-ID`) y la API continúa desde ahí.

### 7.5 Ejecutar el trabajo en segundo plano

La verificación corre como tarea dentro de la API y su estado vive en PostgreSQL. Si el proceso se reinicia, las verificaciones a medias se marcan como «interrumpidas» y se pueden relanzar. Una cola externa sería más robusta, pero es excesiva para este TFM. Se deja como trabajo futuro en un ADR.

### 7.6 Autenticar y separar permisos

- Dos roles: **periodista** (ve y decide sobre lo suyo) y **editor** (ve todo).
- Sesión con cookie segura. El SSE nativo del navegador no permite enviar cabeceras propias, y poner un token en la URL lo dejaría escrito en los registros.

## Arquitectura

```
FastAPI (rutas finas)
   │  valida entrada, identifica al usuario, traduce errores
   ▼
Casos de uso:  StartFactCheck · GetFactCheck · RecordDecision
   │
   ├──► ReportRepository ──► PostgreSQL (SQLAlchemy + Alembic)
   ├──► FactChecker      ──► Workflow de ADK
   └──► AuditLog         ──► tabla de solo inserción
```

`RecordDecision` exige un usuario autenticado. El workflow de ADK no recibe ese caso de uso ni acceso a su tabla, por lo que un agente no puede decidir por una persona.

## Validaciones de seguridad

| Riesgo | Validación |
|---|---|
| Ver fichas ajenas | Comprobación de propietario en cada ruta. Responde 404, no 403, para no confirmar que existen |
| Peticiones a la red interna desde una URL (SSRF) | Solo HTTPS, bloqueo de IP privadas, locales y de metadatos, conexión a la IP ya comprobada, revisión de cada redirección, y límites de tamaño y tiempo |
| Falsificación de peticiones (CSRF) | Cookie `HttpOnly`, `Secure` y `SameSite`, más token CSRF al escribir |
| Inyección SQL | Consultas parametrizadas en todos los casos |
| Abuso y coste | Límite por usuario: verificaciones por hora, simultáneas y longitud del texto |
| Contraseñas | Argon2id y bloqueo progresivo tras varios fallos |
| Auditoría manipulada | El usuario de la aplicación solo puede insertar en esa tabla |
| Fuga en errores y registros | Código de referencia para el usuario. Sin textos, claves ni cookies en los registros |
| Datos guardados sin límite | Plazo de conservación configurable y borrado a petición |

La entrada por URL es el punto más delicado. Si vas justo de tiempo, quítala: pegar el texto cubre el caso de uso.

## Tests unitarios

**Casos de uso, con repositorios en memoria:**

- Aceptar guarda la decisión sin alterar la propuesta.
- Corregir sin motivo se rechaza.
- Rectificar conserva la decisión anterior.
- Exportar una ficha sin decisión, o descartada, devuelve un error y no genera nada (hito 8, punto 8.9).
- Si otra persona decidió antes, se avisa del conflicto y no se sobrescribe.
- Al arrancar, las verificaciones a medias pasan a «interrumpida».

**API:**

- Un texto vacío o demasiado largo devuelve un error claro.
- Un periodista no puede ver la verificación de otro.
- Al reconectar el SSE, no se pierden ni se repiten eventos.
- El contrato OpenAPI no cambia sin que falle un test.

**Seguridad:**

```python
@pytest.mark.parametrize("url", [
    "http://127.0.0.1/", "http://[::1]/", "http://169.254.169.254/",
    "http://10.0.0.5/", "file:///etc/passwd", "https://opensearch:9200/",
])
def test_rejects_internal_addresses(url):
    with pytest.raises(UrlNotAllowed):
        validate_url(url, resolver=fake_resolver)
```

- Una URL pública que redirige a una dirección interna también se rechaza.
- El usuario de base de datos de la aplicación no puede modificar ni borrar auditoría.

## UX/UI

- Los errores dicen qué pasó y qué hacer: «El INE no responde. Puedes reintentarlo o continuar con las demás afirmaciones».
- El trabajo continúa aunque se cierre la pestaña.
- Cancelar tiene efecto inmediato y conserva las fichas terminadas.
- El texto de los errores se define en la API para que sea igual en toda la aplicación.

## Criterios de aceptación

- [ ] Flujo completo por API: enviar texto, seguir el progreso, leer fichas y decidir.
- [ ] De cualquier ficha se puede reconstruir qué vio el sistema y quién decidió qué.
- [ ] Todos los tests de acceso y SSRF están en verde.
- [ ] Las migraciones se aplican y se revierten sin perder datos.
- [ ] El cliente TypeScript se genera a partir del contrato.

## Riesgo principal

Retrasar el contrato hasta tener la API terminada. Ciérralo el primer día, o el frontend quedará bloqueado.
