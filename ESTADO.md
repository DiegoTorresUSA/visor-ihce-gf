# ESTADO DEL PROYECTO - Visor IHCE + Gestión Farmacéutica Colombia

## Última actualización
Fecha: 2026-12-02
Commit de referencia: `eab5bfc` (feat: read IHCE human user from settings)
Cambios locales sin commitear: `app/api/routers/pacientes.py`, `app/templates/pages/pacientes.html`, `app/services/paciente_service.py`, `.gitignore` y este archivo. El `.env` no se versiona (por diseno): se reconstruyo hoy con las credenciales de `AutomatedUatIHCE` y el `IHCE_CLIENT_SECRET` se rota en Azure.

## Resumen de un vistazo

| Incremento | Estado |
| :-- | :-- |
| 0.1 Infraestructura base (config, auth, HTTP, /health) | CERRADO |
| 0.2 Cliente IHCE + contrato de vista de paciente | CERRADO |
| 0.3 Mapper `Patient -> PacienteVista` | CERRADO |
| 0.4 Servicio de pacientes (3 de 3 metodos, validados) | CERRADO |
| 0.5 API + UI (router y plantillas) | CERRADO funcionalmente (buscar, encontrar, no encontrar y fallar) |
| 0.6 Pulido visual y de experiencia | EN CURSO (proximo) |

Ultima accion realizada: la busqueda exacta funciona de punta a punta contra el APIM. El formulario `POST /pacientes/buscar` llama `servicio.buscar_exacto`, recibe un `PacienteVista` y pinta la ficha en la misma pagina. Los tres desenlaces tienen pantalla propia: encontrado (ficha), no encontrado (franja amarilla) y falla del mecanismo (franja roja), con el detalle tecnico solo en la consola. Un documento inexistente se reconoce leyendo el `OperationOutcome` (`MPI-004`), no el status.

Proximo paso: cerrar las dos deudas que hoy hacen que la app mienta cuando algo falla (`RuntimeError` del token -> 500 y `ENVIRONMENT` que reporta `uat_qas` con `.env` en `local`), despues el commit de cierre de 0.5 y luego 0.6 en tres paradas: cascaron (encabezado y navegacion), presentacion de datos (fecha y sexo) y estados (conservar lo escrito).

---

## QUE ESTA HECHO

### 0.1 - Infraestructura base (CERRADO)

- [x] Estructura de carpetas creada (`app/core`, `app/integrations`, `app/schemas`, `app/services`, `app/api`, `app/templates`, `app/static`)
- [x] `.venv` creado e interprete configurado
- [x] `requirements.txt` con dependencias minimas (`requests==2.31.0`, FastAPI, Uvicorn, Pydantic v2, pydantic-settings)
- [x] `app/core/config.py` (pydantic-settings leyendo `.env`)
- [x] `app/core/auth_client.py` (OAuth2 client_credentials)
- [x] `app/core/http_client.py` (`FHIRHttpClient`: headers APIM, reintentos, backoff)
- [x] `app/core/token_manager.py` (cache de token con renovacion anticipada)
- [x] Imports relativos corregidos a `app.core.*`
- [x] `.env` copiado desde `AutomatedUatIHCE` (local, no versionado)
- [x] `.gitignore` y `.env.example` creados
- [x] Git inicializado y repositorio publicado en `github.com/DiegoTorresUSA/visor-ihce-gf`
- [x] `README.md` creado, con auditoria de secretos (`.env` nunca commiteado)
- [x] `app/main.py` con `GET /health`
- [x] Validado con uvicorn: `/health` y `/docs` responden

### 0.2 - Cliente IHCE y contrato de vista (CERRADO)

Codigo:

- [x] `app/integrations/ihce/patient.py` con `consultar_paciente_similar()` y `consultar_paciente_exacto()`, usando `fhir.post(token, path, json_body=...)`
  - Nota: desde 0.4 estas funciones quedaron **sin uso**; el servicio arma el body y llama `_consultar`. No borrar todavia: primero hay que quitar el import muerto del servicio
- [x] `app/schemas/request/paciente_request.py` con `ConsultaPacienteSimilar` y `ConsultaPacienteExacto` (ambos con `usuario_humano` y `crear_json_fhir()`)
- [x] `app/schemas/view/paciente_view.py` con `PacienteVista` (9 campos `Optional[str]`)

Validaciones realizadas:

- [x] `obtener_token_valido()` devuelve un token `str` valido contra el tenant
- [x] `crear_json_fhir()` genera un `Parameters` identico al body de Postman (`identifier.part` + `humanuser`)
- [x] La llamada real a `$consultar-paciente-similar` devuelve un `Bundle` con recursos `Patient`
- [x] `$consultar-paciente-exacto` devuelve un `Patient` suelto, no un `Bundle`

Hallazgos de estructura real del `Patient`:

- [x] `name[]`: `use` (`official`), `family` concatenado, `_family.extension[]` con `ExtensionFathersFamilyName` y `ExtensionMothersFamilyName`, `given[]` ordenado
- [x] `identifier[]`: `use` (`official`), `type.coding[]` con dos codings (`v2-0203/PN` generico y `ColombianPersonIdentifier/CC`), `system` RNEC y `value`

### 0.3 - Mapper `Patient -> PacienteVista` (CERRADO)

Codigo:

- [x] `PacienteVista` ampliado con `@property nombre_completo` (concatenacion filtrada, no entra en `model_dump()`)
- [x] `app/integrations/ihce/paciente_mapper.py` creado con las constantes del dominio:
  - `URL_APELLIDO_PATERNO`
  - `URL_APELLIDO_MATERNO`
  - `SISTEMA_TIPO_DOCUMENTO`
- [x] Helpers privados:
  - `_elegir_nombre(nombres)` -> HumanName oficial, fallback al primero, `{}` si vacio
  - `_valor_extension(extensiones, url)` -> `valueString` o `None`
  - `_apellidos(nombre)` -> `(primer_apellido, segundo_apellido)` con fallback a `family` sin partir
  - `_nombres(nombre)` -> `(primer_nombre, segundo_nombre)` desde `given[]`
  - `_documento(identifiers)` -> `(tipo, numero)`; prefiere `use=official` y exige el CodeSystem colombiano
- [x] Funcion publica `mapear_paciente(patient) -> PacienteVista`
- [x] Sin rastros de depuracion (`print` eliminado) y estilo de firmas corregido

Validaciones realizadas (datos ficticios, sin red):

- [x] `nombre_completo`: completo, parcial y modelo vacio (sin doble espacio, sin `TypeError`)
- [x] `_apellidos`: extensiones, solo `family`, y diccionario vacio
- [x] `_nombres`: dos nombres, uno, ninguno, y tres (el resto se une en el segundo)
- [x] `_documento`: pasaporte antes que CC oficial, lista vacia, identificador sin `type`
- [x] `mapear_paciente`: paciente completo mapea los 9 campos; `{}` devuelve todos en `None`

Errores de aprendizaje documentados:

- [x] `return` mal indentado dentro del `for` cortaba la busqueda en la primera vuelta
- [x] El REPL conserva modulos en `sys.modules`: hay que reiniciar el interprete o usar `importlib.reload`
- [x] Diferencia entre `Response` crudo, `Bundle` y `Patient`: el mapper solo recibe el `Patient`

### 0.4 - Servicio de pacientes (CERRADO)

El servicio es una **clase** (`PacienteService`), no funciones sueltas, porque tiene dependencias inyectables: el cliente HTTP y el proveedor de token.

Codigo construido:

- [x] `ErrorConsultaIHCE` -> falla de transporte o de formato al hablar con el mecanismo
- [x] `PacienteNoEncontrado` -> la consulta se completo pero no devolvio pacientes
- [x] `_extraer_pacientes(payload)` -> acepta un `Bundle` y tambien un `Patient` suelto; cualquier otro `resourceType` es `ErrorConsultaIHCE`
- [x] `PacienteService.__init__(self, cliente, token=obtener_token_valido)` -> guarda `self._cliente` y `self._token` (la funcion, no el token). Sin parentesis: el token se pide cuando se usa, no al importar
- [x] `PacienteService._consultar(self, path, body) -> dict` -> token + `post` + status 2xx + JSON, con dos `try` angostos

Validacion de `_consultar` (CERRADA):

Script `probar_consultar.py` en la raiz (versionado en `60b1393`). Usa un `ClienteFalso` con metodo `post`, un `token_falso()` y `requests.Response` reales fabricados sin red. Resultado: 5 de 5.

- [x] 200 + `Bundle` vacio -> devuelve el `dict`
- [x] 502 -> `ErrorConsultaIHCE` con status + path + cuerpo recortado
- [x] 200 + cuerpo no JSON (HTML) -> `ErrorConsultaIHCE`
- [x] timeout de red -> `ErrorConsultaIHCE` **sin tocar `response`** (delata el `UnboundLocalError` de la version rota)
- [x] 300 -> `ErrorConsultaIHCE` (borde de la familia 2xx)

Nota: en la consola de PowerShell la tilde de `fallo` sale mal renderizada. Es la codepage, no el codigo.

Implementacion de `buscar_similar` (CERRADA):

Cinco paradas, cada una con una unica responsabilidad:

- [x] Parada 1: armar el `Parameters` con `ConsultaPacienteSimilar(...)` + `crear_json_fhir()` (argumentos con nombre: Pydantic v2 no acepta posicionales)
- [x] Parada 2: `self._consultar(settings.IHCE_CONSULTAR_PACIENTE_SIMILAR, body)` -> devuelve el `payload`
- [x] Parada 3: `_extraer_pacientes(payload)` -> lista de `Patient`
- [x] Parada 4: si la lista viene vacia -> `PacienteNoEncontrado` (mensaje sin numero de documento)
- [x] Parada 5: `for` + `append` con `mapear_paciente()` y `return vistas`
- [x] Decision: el `path` sale de `settings` dentro del servicio; la URL base la arma `http_client`
- [x] Decision: mapeo con `for` + `append` por claridad didactica
- [x] Borrada la funcion antigua `buscar_paciente_similar()`, que tenia un bug latente (Pydantic v2 no acepta argumentos posicionales y nunca se ejecuto)

Validacion de `buscar_similar` (CERRADA):

- [x] `Bundle` vacio (`entry: []`) -> `PacienteNoEncontrado`
- [x] `Bundle` con un `Patient` -> 1 `PacienteVista` con `nombre_completo` "Juan Perez" y documento `CC 12345678`
- [x] Los 5 casos de `_consultar` siguen pasando despues del cambio

Implementacion de `buscar_exacto` (CERRADA):

- [x] Parada 1: `ConsultaPacienteExacto(...)` + `crear_json_fhir()`
- [x] Parada 2: `self._consultar(settings.IHCE_CONSULTAR_PACIENTE_EXACTO, body)`
- [x] Parada 3: `_extraer_pacientes(payload)` -> lista de `Patient` (acepta el `Patient` suelto)
- [x] Parada 4: si la lista viene vacia -> `PacienteNoEncontrado`
- [x] Cierre: `mapear_paciente(pacientes[0])` -> un solo `PacienteVista`, porque el endpoint exacto no devuelve conjuntos
- [x] Nombre `buscar_exacto`, paralelo a `buscar_similar` (no `obtener_exacto`)
- [x] Se acepta la duplicacion de las dos lineas de armado del body entre ambos metodos (regla de tres)

Validacion de `buscar_exacto` (CERRADA):

- [x] `Patient` suelto -> 1 `PacienteVista` con `nombre_completo` "Juan Perez" y documento `CC 12345678`
- [x] El cliente falso registra el path y se confirma `/Patient/$consultar-paciente-exacto` (el similar usa `/rda/Patient/...`)
- [x] Los 5 casos de `_consultar` y las pruebas de `buscar_similar` siguen pasando

Cierre del incremento (CERRADO):

- [x] `servicio = PacienteService(fhir)` a nivel de modulo, al final del archivo (la clase se define antes de instanciarse)
- [x] `from app.core.http_client import fhir` en la cabecera
- [x] Verificado: `type(servicio).__name__ == "PacienteService"`, `_cliente` es `FHIRHttpClient` y `callable(servicio._token)` es `True`
- [x] Verificado: `dir(PacienteService)` -> `['_consultar', 'buscar_exacto', 'buscar_similar']`
- [x] Importar el modulo **no** dispara una llamada a Azure (el default guarda la funcion)
- [ ] Prueba real contra el APIM con datos ficticios, una vez (opcional, ya no bloquea el cierre)

Decisiones de diseno (cerradas):

- El servicio es la unica capa que conoce la red; el mapper no hace HTTP.
- Dos excepciones de dominio distintas: transporte/formato vs. "no vino ningun paciente".
- `try` angostos: uno por operacion que puede fallar (la llamada y el parseo JSON).
- Exito = familia **2xx**, no `== 200`.
- Mensaje de error con status + `path` + `response.text[:300]` (recortado, nunca completo).
- `raise ... from e` en toda traduccion de excepcion, para conservar la causa original.
- `_consultar` es privado: nadie fuera de la clase lo llama.
- El `path` sale de `settings` dentro del servicio: el router nunca ve endpoints del mecanismo.
- Inyeccion de dependencias con valor por defecto: la dependencia real es el default; las pruebas la reemplazan.
- El router de 0.5 solo importara `servicio`; no sabra nada de Azure, tokens ni `fhir`.
- `servicio` es una instancia unica de modulo (singleton practico de Python): conserva la cache de token del `token_manager` y la configuracion del cliente HTTP.

Errores de aprendizaje documentados (0.4):

- [x] `except` de red que usaba `response` -> `UnboundLocalError`: si `post` falla, `response` nunca se asigna
- [x] Condicion de status invertida (`if status in (2xx): raise`)
- [x] Enumerar codigos de exito en una tupla es fragil; la familia 2xx es el contrato
- [x] `except HTTPError` no atrapa `Timeout` ni `ConnectionError`: son hermanos, no hijos
- [x] `from e` conserva el traceback original; sin el, el mensaje dice "During handling..."
- [x] Anidacion: la `def` de un metodo va a 4 espacios y su cuerpo a 8. Sin la linea `class`, todo parece plano
- [x] Diferencia entre la funcion `obtener_token_valido` y su resultado `obtener_token_valido()`
- [x] Pydantic v2 no acepta argumentos posicionales en el constructor: usar siempre `campo=valor`
- [x] Un `"""..."""` que no es la primera linea de la funcion no es docstring: para separar bloques, usar `#`
- [x] El `if __name__ == "__main__":` va al final del archivo; las funciones se definen antes de usarse (Python lee de arriba abajo)
- [x] Nombrar el parametro igual que el campo del esquema evita dos nombres para el mismo dato
- [x] Un valor por defecto que es una **funcion** se escribe sin parentesis: con parentesis se ejecuta al importar
- [x] `servicio = PacienteService(fhir)` va despues de la clase: Python lee de arriba abajo y si no, `NameError`
- [x] Diferencia entre "el nombre de la funcion" (`__defaults__` lo muestra como `<function ...>`) y "su resultado"
- [x] Un cliente falso que ignora el `path` da una falsa sensacion de seguridad: registrar `paths` convierte la prueba en una verificacion real del endpoint
- [x] Patrones en uso: arquitectura en capas, inyeccion de dependencias, adaptador (capa anticorrupcion) y fachada. No hay MVC ni Repository porque no hay base de datos

### 0.5 - API + UI (CERRADO funcionalmente)

Objetivo: exponer el servicio en pantalla sin que el router sepa nada de FHIR, tokens ni APIM.

Infraestructura de plantillas:

- [x] `jinja2==3.1.4` agregado a `requirements.txt` (FastAPI no lo trae por defecto). Bloqueante: sin el, `Jinja2Templates` falla al importar
- [x] `app/core/templates.py` con `templates = Jinja2Templates(directory=Path(__file__).resolve().parents[1] / "templates")`
- [x] La ruta se calcula desde `__file__`, no desde el directorio de trabajo: `parents[0]` es `app/core`, `parents[1]` es `app`
- [x] `templates` es un objeto unico de modulo, igual que `servicio`: todos los routers lo importan
- [x] `app/templates/base.html` con daisyUI 4.12.14 + Tailwind por CDN (versiones fijadas) y `{% block contenido %}{% endblock %}`
- [x] `app/templates/pages/home.html` con `{% extends "base.html" %}`

Routers:

- [x] `app/api/routers/home.py` -> `GET /` (portada)
- [x] `app/api/routers/pacientes.py` -> `APIRouter(prefix="/pacientes")`
  - [x] `GET /pacientes` -> formulario vacio
  - [x] `POST /pacientes/buscar` -> recibe `tipo_documento` y `numero_documento` con `Form(...)`
  - [x] llama `servicio.buscar_exacto(...)` y pinta la ficha del paciente en la misma pagina
- [x] `app/main.py` importa los **modulos** (`from app.api.routers import home, pacientes`) en vez de los dos `router`, que colisionan
- [x] `app.include_router(home.router)` y `app.include_router(pacientes.router)`

Rutas registradas hoy: `/`, `/pacientes`, `/pacientes/buscar`, `/health`, `/docs`.

Datos de identidad:

- [x] `usuario_humano` **no** viene del formulario: es la identificacion del profesional que consulta y se lee de `settings.USUARIO_HUMANO`
- [x] `USUARIO_HUMANO` agregado a `Settings` con alias `IHCE_USUARIO_HUMANO`
- [x] `.env` local con el valor real; `.env.example` con `CC-00000000` de mentira
- [x] Decision: un campo de auditoria falsificable desde el navegador no sirve; hasta que exista login, el valor es configuracion del servidor
- [x] Deuda anotada: el router importa `settings`, lo cual es una concesion temporal; con autenticacion ese dato saldra de la sesion

Ficha del paciente (decision de alcance cerrada):

- [x] La ficha se pinta **inline** en `pages/pacientes.html`: un solo POST devuelve el `PacienteVista` y la plantilla lo muestra debajo del formulario
- [x] `{% if paciente %}` (no `{% if pacientes %}`): el contrato cambio de lista a objeto unico
- [x] Los 8 campos visibles con `{{ valor or "—" }}`: documento (tipo + numero), nombres, apellidos, fecha y sexo
- [x] `paciente.nombre_completo` sin parentesis, aunque sea `@property`: Jinja la invoca sola
- [x] Se descarto la ruta por id (`GET /pacientes/{id}`) y la plantilla `pages/paciente.html` separada
- [x] Razon: sin tabla ni base de datos, una URL que solo contiene el id no aporta nada; un segundo request para mostrar lo que ya vino en el primero es una abstraccion que no paga alquiler
- [x] La ruta por id queda como posible incremento futuro **solo** si aparece la necesidad de enlazar o compartir una ficha

Manejo de errores en pantalla:

- [x] `try/except` alrededor de `servicio.buscar_exacto`
- [x] `PacienteNoEncontrado` -> aviso amarillo ("no se encontraron pacientes con ese documento")
- [x] `ErrorConsultaIHCE as e` -> `print` del detalle tecnico + aviso rojo ("no pudimos consultar el mecanismo")
- [x] El usuario nunca ve una excepcion ni un traceback; el detalle tecnico va a la consola
- [x] Las dos excepciones son hermanas (no hay jerarquia entre ellas), asi que el orden de los `except` es indiferente: a diferencia de `HTTPError` vs `Timeout`
- [x] `{% if aviso %}` con `alert alert-{{ tipo_aviso }}`: `{{ }}` tambien funciona dentro de un atributo

Contrato de "no encontrado" (hallazgo, CERRADO):

- [x] Exacto **no** usa `200` + `Bundle` vacio: responde `400` con un `OperationOutcome`, `issue[0].code = "not-found"` y `details.coding[0].code = "MPI-004"`
- [x] Similar usa `200` + `Bundle` con `entry: []`; son dos formas distintas de decir lo mismo y el servicio soporta ambas
- [x] `_es_no_encontrado(payload)` exige **las dos** condiciones: `resourceType == "OperationOutcome"`, `issue.code == "not-found"` y algun codigo `MPI-*`
- [x] La doble condicion es deliberada: un `not-found` generico (por ejemplo, una ruta mal escrita) debe seguir siendo `ErrorConsultaIHCE`, no disfrazarse de "paciente inexistente"
- [x] `_consultar` parsea el cuerpo con `try/except ValueError` (no solo `JSONDecodeError`): un HTML de proxy o un cuerpo vacio no rompen la deteccion
- [x] Verificado con cliente falso: `200 + Patient` -> ficha; `400 + MPI-004` -> `PacienteNoEncontrado`; `400 + not-found` sin `MPI` -> `ErrorConsultaIHCE`; `400 + not-found` con otro codigo -> `ErrorConsultaIHCE`; `400 + HTML` -> `ErrorConsultaIHCE`; `502 + JSON` -> `ErrorConsultaIHCE`
- [x] Verificado en la web: documento inexistente -> `200` + `alert-warning` (amarillo), sin `alert-error`

Incidente del `.env` (aprendizaje operativo):

- [x] El `.env` fue sobrescrito por un esqueleto con valores `dummy` el 2026-12-02 a las 16:08; el sintoma visible fue un `500 Internal Server Error` al buscar
- [x] Cadena del fallo: sin credenciales, `get_access_token` devuelve `None`; `obtener_token_valido` lanza `RuntimeError`; el router no lo atrapa y FastAPI lo convierte en 500
- [x] El `.env` se reconstruyo desde `AutomatedUatIHCE/.env` (tenant, client id, scope, APIM URL, subscription key, API key) y se corrigieron las rutas a las reales
- [x] El `IHCE_CLIENT_SECRET` no se pudo recuperar: Azure solo muestra el valor al crearlo. Se creo uno nuevo y se probo antes de escribirlo
- [x] `AADSTS7000222` = secreto vencido; `AADSTS7000215` = secreto invalido o de otra app. Confundirlos hace perder tiempo
- [x] `.env*` quedo cubierto por `.gitignore` (`!.env.example` mantiene la plantilla versionada)

Validaciones realizadas (contra el APIM real y con datos ficticios):

- [x] El token se obtiene (tras corregir el `client_secret` vencido: `AADSTS7000215`)
- [x] `$consultar-paciente-exacto` con `usuario_humano` en formato `CC-80029808` devuelve un `Patient` y la ficha lo pinta
- [x] La ruta equivocada y el 400 con `OperationOutcome` quedaron visibles gracias al mensaje de `_consultar`
- [x] La pagina conserva los estilos solo si el `{% extends %}` esta presente: sin el, Jinja sirve el fragmento y no hay `<head>` ni CSS

Decisiones cerradas:

- El router no conoce FHIR, ni `fhir`, ni `obtener_token_valido`, ni los `path` del mecanismo
- Un router por tema, con `prefix`; los nombres de ruta internos son relativos al prefix
- `@router.get("")` y no `"/"` para evitar la redireccion de barra final
- `POST` y no `GET` para la busqueda: el numero de documento no debe quedar en la URL, el historial ni los logs
- Los nombres de los parametros de `Form(...)` deben coincidir con los `name` del HTML; si no, 422 o campo vacio
- El objeto `templates` vive en `app/core/`, no en cada router
- La UI usa `buscar_exacto` (un `Patient`, una ficha), no `buscar_similar`: la busqueda por documento es una identidad, no una lista de candidatos
- `buscar_similar` se conserva en el servicio y sigue probado, pero la UI no lo usa; no se borra porque documenta el otro contrato del mecanismo
- El status HTTP por si solo nunca decide "no encontrado": la decision se toma leyendo el cuerpo (`OperationOutcome`/`MPI-*` o `Bundle` vacio)
- Una sola ruta `POST /pacientes/buscar`: sin ruta por id, sin ficha en URL, sin segundo request

Errores de aprendizaje documentados (0.5):

- [x] `from requests import request` trae la funcion HTTP de `requests`, no el `Request` de FastAPI; el sintoma fue `'function' object has no attribute 'get'`
- [x] `TemplateResponse` necesita `request` en la firma **y tipado** como `fastapi.Request`: FastAPI inyecta por la anotacion, no por el nombre
- [x] Sin `{% extends "base.html" %}` no hay error, solo una pagina sin estilos: el sintoma silencioso hay que buscarlo con `Ctrl+U` (debe empezar con `<!DOCTYPE html>`)
- [x] `SyntaxError: '(' was never closed` al borrar la lista de parametros: la firma termina en `):` en la columna cero, y solo despues empieza el cuerpo
- [x] Una llamada al servicio escrita como valor por defecto dentro de `def` se ejecutaria al importar
- [x] Dos routers llamados `router` importados con `from ... import router` se pisan en silencio: importar los modulos
- [x] `@router.post(...)` se ejecuta al importar (registra); la funcion se ejecuta al llegar la peticion
- [x] La plantilla no lee el request: lee el diccionario de contexto. Por eso una llave mal escrita no da error, solo un hueco vacio
- [x] `{% if %}` en Jinja evalua truthiness, no existencia: un `""` es falso
- [x] Importar la configuracion lee `.env` una sola vez; `--reload` no vigila `.env`, hay que reiniciar uvicorn
- [x] `AADSTS7000215` significa secreto invalido o vencido, no un bug de codigo; el `client_id` puede ser correcto
- [x] La consola de PowerShell miente con acentos y guiones largos (codepage); hay que verificar los bytes del archivo antes de "arreglar" algo que no esta roto
- [x] Verificar antes de arrancar el servidor: `py -c "from app.main import app; print([r.path for r in app.routes])"` detecta errores de sintaxis e imports sin esperar a uvicorn
- [x] Windows permite **dos sockets en el mismo puerto** (`SO_REUSEADDR`): no siempre hay "address already in use". Si algo responde distinto a tu codigo, primero pregunta quien esta respondiendo (`netstat -ano` + PID)
- [x] `pkill -f uvicorn` se mata a si mismo porque el patron aparece en la linea de comandos del shell; usar `pkill -f "[u]vicorn"` o matar por PID
- [x] Una falla de configuracion no debe llegar al usuario como `500`: el `RuntimeError` del token se traduce a `ErrorConsultaIHCE` en la capa que conoce el fallo (pendiente)
- [x] Un `500` sin traceback en pantalla se diagnostica por capas: primero reproducir la excepcion fuera de FastAPI (token, servicio), no adivinar en la plantilla

---

## QUE FALTA

### 0.5 - Lo que falta para cerrarlo

Ya no falta funcionalidad: buscar, encontrar, no encontrar y fallar tienen pantalla. Falta dejarlo escrito y tapar dos huecos que hoy hacen que la app mienta.

- [ ] Commit del cierre funcional: `feat(ihce): map MPI-004 not-found outcome to PacienteNoEncontrado` + `feat(ui): search exact patient and render card`
- [ ] Commit de esta actualizacion de `ESTADO.md` (`docs:`)
- [ ] **Deuda visible**: envolver `self._token()` en `_consultar` con `try/except RuntimeError` y relanzar como `ErrorConsultaIHCE(...) from e`. Hoy una falla de credenciales llega como `500`, no como franja roja
- [ ] **Deuda de configuracion**: `settings.ENVIRONMENT` devuelve `uat_qas` aunque el `.env` diga `APP_ENV=local`, porque `os.getenv` se evalua en el cuerpo de la clase antes de que pydantic lea el archivo

### 0.6 - Pulido visual y de experiencia (EN CURSO)

- [ ] Enlace en la portada (`/`) hacia `/pacientes` y quitar el boton "Probar estilos"
- [ ] Encabezado y navegacion en `base.html` (Inicio / Pacientes), heredado por todas las paginas
- [ ] Jerarquia visual: titulo, subtitulo y espaciado consistente en cada pagina
- [ ] Ancho maximo y composicion del formulario y de la ficha
- [ ] Traducir `sexo` (`male`/`female`) a etiquetas legibles en la plantilla; el modelo conserva el codigo FHIR
- [ ] Normalizar la fecha en el mapper (cortar `T00:00:00`) y formatearla para el humano en la plantilla: son dos responsabilidades distintas
- [ ] Estados: cargando, sin resultados, error del mecanismo
- [ ] Conservar `tipo_documento` seleccionado y `numero_documento` escrito despues de una busqueda (hoy el formulario se limpia)
- [ ] Responsive (portatil 1366 y movil)
- [ ] Accesibilidad: contraste, foco visible y `label for` en los campos
- [ ] Servir Tailwind/daisyUI compilados desde `app/static/` en vez del CDN (el CDN de Tailwind es solo para desarrollo)
- [ ] Decidir si se usa HTMX para la busqueda sin recargar (hoy es un `POST` clasico)

### Pendientes transversales

- [x] Quitar el `print("revisando:", ...)` de `_valor_extension`
- [x] Corregir estilo: `def _documento (` -> `def _documento(`
- [x] Eliminar imports muertos en `paciente_service.py` (incluido el de `patient.py`)
- [x] Commit del incremento 0.3 (`6369381`)
- [x] Cierre de 0.4: `3e83170` (feat), `da860bc` (test), `b0c748b` (docs)
- [x] Cierre de la primera mitad de 0.5: `f6531c8`, `e1cd761`, `eab5bfc`
- [ ] **`token_manager`**: hoy convierte un 401 de Azure en "No se pudo obtener token de acceso". Debe incluir status + `response.text[:300]`, como `_consultar`. Costo bajo, ahorro alto cuando vuelva a fallar
- [ ] `_consultar` corta el cuerpo a 300 caracteres: al depurar un `OperationOutcome` el `diagnostics` queda fuera. Subirlo temporalmente y devolverlo
- [ ] Orden de imports en `paciente_service.py` (`import requests` al final) y estilo de la llamada en `pacientes.py` (argumentos desalineados)
- [ ] Decidir si `app/schemas/fhir/` (creado y vacio) se usa para modelos FHIR o se elimina
- [ ] `app/integrations/ihce/patient.py` quedo redundante (nadie lo importa). Decidir si se reduce a constantes o se elimina
- [ ] Convertir `probar_consultar.py` en `tests/test_paciente_service.py` con `pytest` y `parametrize` (incremento propio). Requiere agregar `httpx` para probar rutas con `TestClient`
- [ ] Los seis casos de `_es_no_encontrado` (MPI-004, sin MPI, otro codigo, HTML, 502) hoy solo se probaron con un script temporal: agregarlos al arnes versionado para que la regla no se pierda
- [ ] `birthDate` no siempre es `YYYY-MM-DD`: FHIR permite `YYYY-MM` y `YYYY`. El mapper debe normalizar antes de que la vista formatee
- [x] Confirmar que `.env` sigue fuera de Git (verificado: no aparece en `git ls-files`)

---

## Contrato de vista de paciente (CERRADO)

| Campo vista | Origen FHIR | Regla |
| :-- | :-- | :-- |
| id_paciente | Patient.id | directo |
| tipo_documento | identifier[].type.coding[].code | solo coding con system `https://fhir.minsalud.gov.co/rda/CodeSystem/ColombianPersonIdentifier`; si falta -> None |
| numero_documento | identifier[].value | del identifier elegido (preferir use=official) |
| primer_nombre | name[use=official].given[0] | fallback: primer name |
| segundo_nombre | given[1:] unido con espacio | None si vacio |
| primer_apellido | _family.extension[ExtensionFathersFamilyName].valueString | fallback: family completo |
| segundo_apellido | _family.extension[ExtensionMothersFamilyName].valueString | fallback: None |
| fecha_nacimiento | Patient.birthDate | directo YYYY-MM-DD (normalizacion pendiente) |
| sexo | Patient.gender | codigo crudo, sin traducir |
| nombre_completo | propiedad calculada | concatenacion de nombres y apellidos |

Reglas: no usar `coding[0]` a ciegas; no partir `family` por espacios.

URLs confirmadas:

- `https://fhir.minsalud.gov.co/rda/StructureDefinition/ExtensionFathersFamilyName` -> apellido paterno
- `https://fhir.minsalud.gov.co/rda/StructureDefinition/ExtensionMothersFamilyName` -> apellido materno
- `https://fhir.minsalud.gov.co/rda/CodeSystem/ColombianPersonIdentifier` -> tipo de documento colombiano

---

## Como retomar

1. Leer este archivo y `PROMPT_MENTOR.md`.
2. Validar que el entorno sigue sano:

```bash
py -c "from app.services.paciente_service import PacienteService, ErrorConsultaIHCE, PacienteNoEncontrado; from app.integrations.ihce.paciente_mapper import mapear_paciente; print('IMPORTS OK')"
```

3. Confirmar que la clase expone lo esperado:

```bash
py -c "from app.services.paciente_service import PacienteService; print([n for n in dir(PacienteService) if not n.startswith('__')])"
```

Resultado esperado hoy: `['_consultar', 'buscar_exacto', 'buscar_similar']`.

Comprobar tambien la instancia compartida:

```bash
py -c "from app.services.paciente_service import servicio; print(type(servicio).__name__, '|', type(servicio._cliente).__name__); print('token es funcion:', callable(servicio._token))"
```

Resultado esperado: `PacienteService | FHIRHttpClient` y `token es funcion: True`.

4. Re-ejecutar la validacion del servicio si se toco:

```bash
py probar_consultar.py
```

5. Confirmar que las rutas y las plantillas siguen conectadas:

```bash
py -c "from app.main import app; print([r.path for r in app.routes])"
py -c "from app.core.templates import templates; print(templates.env.loader.searchpath)"
```

Esperado: la lista incluye `/`, `/pacientes`, `/pacientes/buscar` y `/health`, y la ruta de plantillas termina en `app\templates`.

6. Continuar por el cierre de **0.5**: commit del codigo y de este archivo, y las dos deudas (`RuntimeError` del token y `ENVIRONMENT`). Despues, **0.6** en tres paradas: cascaron (encabezado, navegacion, portada), presentacion de datos (fecha y sexo) y estados (conservar lo escrito).

---

## Notas

- Usar siempre `README_VISOR_IHCE_GESTION_FARMACEUTICA.md`, `PROMPT_MENTOR.md` y `ESTADO.md` al retomar sesion
- Ir un paso a la vez; un incremento pequeno por turno
- Mantener coherencia con `AutomatedUatIHCE`
- Codigo minimo, explicar primero, preguntar si hay duda
- El mapper debe vivir en `app/integrations/ihce/`, no en el modelo de vista ni en el router: es capa anticorrupcion de protocolo
- `mapear_paciente` no hace HTTP: recibe un `Patient` ya descargado. La red es responsabilidad del servicio.
- `identifier` es 0..* y puede venir vacio: nunca indexar `[0]` sin comprobar
- `name` es 0..*: filtrar por `use=official` y caer al primero solo como fallback
- La fuente es autoritativa (maestro de personas / RNEC), pero "autoritativo" no implica "siempre completo": el fallback cubre ausencia, no desconfianza
- Mientras se trabaja en REPL, reiniciar el interprete tras editar un modulo ya importado
- Un metodo no se da por cerrado hasta que tiene su prueba con cliente falso (sin red)
- Toda plantilla que herede de `base.html` debe empezar con `{% extends "base.html" %}`; sin el no hay CSS, y no se produce ningun error
- Los datos de identidad de quien consulta (`usuario_humano`) no se leen del formulario: son falsificables y quedan como autor en la auditoria del mecanismo
- Cualquier cambio en `.env` exige reiniciar uvicorn: `settings` se lee una sola vez al importar
- El `.env` no esta en git a proposito. Si se pierde, no hay historial que lo devuelva: el secreto se rota en Azure y se pega a mano, nunca se comparte por chat ni se sube al repo
- "No encontrado" se decide leyendo el cuerpo de la respuesta, no el status: exacto usa `400 + OperationOutcome/MPI-*`, similar usa `200 + Bundle` vacio
- Un cliente falso que ignora el `path` da falsa seguridad: registrar los paths convierte la prueba en una verificacion real del endpoint
- El usuario final nunca ve excepciones ni tracebacks: ve un `aviso` en su idioma, y el detalle tecnico va a la consola
- El router no debe crecer en responsabilidades: si algo no es "recibir, delegar y renderizar", va a otra capa
