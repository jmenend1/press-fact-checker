# Hito 10. Empaquetar, redactar la memoria y preparar la defensa

**Depende de:** todos · **Esfuerzo:** 30 h · **MVP:** sí

## Objetivo

Que el tribunal pueda instalar la aplicación, entender las decisiones y ver una demo que funcione aunque falle Internet.

## Puntos del hito

### 10.1 Preparar la versión entregable

- Etiqueta `v1.0.0` con imágenes construidas y versiones fijadas.
- Instalación en tres pasos: clonar, copiar `.env.example` y `docker compose up`.
- Datos de ejemplo que se cargan con un comando.
- Prueba de instalación en un equipo que nunca haya tenido el proyecto.

### 10.2 Crear un modo demo sin red

Usa respuestas guardadas del modelo, del INE y del índice. La interfaz muestra de forma visible «Modo demo: respuestas grabadas», y en la defensa se dice.

### 10.3 Escribir la documentación

| Documento | Para quién |
|---|---|
| `README.md` actualizado | Quien llega por primera vez |
| Guía de instalación y problemas frecuentes | Tribunal |
| Guía de verificación (hito 1) | Periodistas |
| ADR | Desarrolladores |
| Límites conocidos | Todos |

### 10.4 Redactar la memoria

| Capítulo | Sale de |
|---|---|
| Introducción y motivación | README e hito 1 |
| Estado del arte | Fact-checking automático, RAG y agentes |
| Requisitos | Hito 1 |
| Arquitectura | Hitos 2 a 7 y los ADR |
| Implementación con TDD | Historial de commits, sobre todo del hito 3 |
| Interfaz y prueba con usuarios | Hito 8 |
| Evaluación y resultados | Hito 9 |
| Ética, legalidad y límites | Puntos 10.5 y 10.6 |
| Conclusiones y trabajo futuro | Punto 10.6 |

Escribe media página al cerrar cada hito. Dejar la memoria para el final es la causa más habitual de retraso.

### 10.5 Tratar la ética y la legalidad

- **Reglamento europeo de IA.** El artículo 50.4 obliga a avisar cuando se publica texto generado por IA sobre asuntos de interés público. Hay una excepción si existe revisión humana o control editorial y alguien asume la responsabilidad de la publicación. La decisión auditada del hito 7 ayuda a acreditar esa revisión. Debe ser una revisión de fondo, no un clic. Conviene que lo confirme un asesor jurídico antes de un uso real.
- **Protección de datos.** Qué se guarda, cuánto tiempo y cómo se borra.
- **Derechos de autor.** Solo fuentes abiertas o textos propios.
- **Sesgos.** La elección de indicadores y fuentes ya es una decisión editorial. El catálogo es público y se puede discutir.

### 10.6 Plantear el trabajo futuro

- Conectar el archivo de un periódico implementando `EvidenceSearcher`, con los permisos y derechos resueltos.
- Integración con el gestor de contenidos de la redacción.
- Inicio de sesión corporativo y cola de trabajos externa.
- Exportación a ClaimReview.
- Transcripción de discursos en directo.

### 10.7 Preparar la defensa (guion de 15 minutos)

| Minuto | Contenido |
|---|---|
| 0-2 | «El paro juvenil bajó un 10 %». ¿Verdadero o falso? |
| 2-4 | Por qué un LLM solo no basta |
| 4-7 | Arquitectura: la IA propone, el código comprueba y la persona decide |
| 7-11 | Demo: caso correcto, caso engañoso, abstención e intento de manipulación |
| 11-13 | Resultados con sus intervalos y sus errores |
| 13-15 | Límites y siguientes pasos |

Ajusta los tiempos a lo que marque el máster.

**Preguntas probables:**

- ¿Por qué MCP y no funciones internas? → Hito 5: otro cliente puede reutilizar las herramientas.
- ¿Por qué varios agentes? → Hito 6: investigador y juez tienen permisos distintos.
- ¿Cómo sabes que no inventa las citas? → Hito 6: las valida el código.
- ¿Qué pasa si el INE corrige un dato? → Hito 3: copia fechada.
- ¿No acabará el periodista aceptándolo todo? → Hito 8: la prueba con un error a propósito.

## Arquitectura

```
Perfil dev          recarga automática, puertos internos visibles
Perfil demo         respuestas grabadas, sin claves ni Internet
Perfil production   HTTPS, un solo puerto, copias de seguridad
```

Los tres usan las mismas imágenes. El modo demo solo cambia los adaptadores del modelo y de las fuentes: es la prueba práctica de que la arquitectura hexagonal funciona.

## Validaciones de seguridad

- [ ] Ningún secreto en el repositorio, en su historial ni en las imágenes.
- [ ] Claves usadas en desarrollo revocadas y sustituidas.
- [ ] Sin contraseñas por defecto: la aplicación no arranca con los valores de ejemplo.
- [ ] HTTPS y cabeceras de seguridad comprobadas en el perfil de producción.
- [ ] Copia de seguridad de PostgreSQL **restaurada** con éxito, no solo creada.
- [ ] Sin fallos críticos conocidos en dependencias e imágenes.
- [ ] Capturas y vídeos sin claves, nombres reales ni textos internos.
- [ ] Licencias de las dependencias, del modelo de vectores y del corpus revisadas.

## Tests unitarios

- **Humo:** tras arrancar los contenedores, una verificación de ejemplo termina correctamente.
- **Modo demo:** funciona con la red desconectada y muestra su aviso.
- **Configuración:** el perfil de producción no arranca con contraseñas de ejemplo.
- **Migraciones:** una base de datos vacía llega a la última versión.
- **Documentación:** los comandos del README se ejecutan en CI.
- **Informe final:** número de tests, cobertura por capa y dos o tres ciclos rojo-verde-refactor comentados.

## UX/UI

- Revisión final con la lista de accesibilidad del hito 8.
- Comprobar que todo se lee en un proyector: tamaño de letra, contraste y zoom del 150 %.
- Primera visita: un ejemplo cargado con un clic, sin tutorial.
- Página «Cómo funciona», con los límites del sistema en lenguaje claro.
- Vídeo de respaldo de la demo, de 3 minutos.

## Criterios de aceptación

- [ ] Otra persona instala la aplicación en menos de 15 minutos siguiendo solo el README.
- [ ] La demo se completa sin conexión a Internet.
- [ ] La memoria incluye resultados, errores y límites.
- [ ] Dos ensayos cronometrados de la defensa, uno con público.
- [ ] Todos los requisitos del máster están señalados en la memoria.

## Riesgo principal

Añadir funciones la última semana. Congela el código al empezar este hito y corrige solo fallos.
