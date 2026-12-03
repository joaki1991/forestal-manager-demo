Prueba técnica: desarrollador/a Full Stack
1. Qué te pedimos
Queremos que construyas una pequeña demo de una plataforma de gestión forestal que trabaja
con datos reales del Catastro. No hace falta que sepas nada de datos geográficos: en el
apartado 4 te explicamos lo que necesitas. Cómo lo programes y con qué librerías es decisión tuya.
Lo que nos interesa ver es cómo construyes, cómo compruebas lo que construyes y cómo lo
explicas.
2. Condiciones
Tiempo Entre 4 y 6 horas. Si llegas a las 6, para y cuéntanos en el README qué te ha faltado y

cómo lo harías.

Fecha límite Domingo 6 de diciembre a las 23:59.
Material Solo este documento. Los datos los consultas tú en el servicio público del Catastro, que

es gratuito y no pide registro.

Equipo Python 3.11 o superior, Node.js 20 o superior y PostgreSQL (con Docker es lo más

cómodo). Si algo no te funciona, escríbenos antes de empezar.

Lenguajes El cálculo, en Python. La API, en Node.js o en Python. El frontend, en React.
3. Uso de herramientas de IA
Puedes usar la IA que uses normalmente (Copilot, Claude, ChatGPT, Cursor...). Te pedimos un
fichero AI_LOG.md donde cuentes qué herramientas has usado, para qué, y al menos dos casos
en los que la IA se equivocó o se quedó corta y cómo te diste cuenta.
Explica por escrito, en el README y en RESULTADOS.md, por qué tomaste cada decisión.
4. Lo que necesitas saber
Coordenadas y superficie
Un sistema de coordenadas (CRS) indica cómo hay que interpretar los números de una geometría.
Se identifica con un código EPSG. Estos son los que aparecen en la prueba:
Código Qué es Unidades
EPSG:23030 ED50 / UTM huso 30. Sistema antiguo, todavía habitual en planos y

escrituras.

metros

EPSG:258xx ETRS89 / UTM huso xx (28, 29, 30 o 31). Sistema oficial actual en

España.

metros

EPSG:4258 ETRS89 en grados (longitud y latitud). Es el que usa el Catastro en

esta prueba.

grados

Las coordenadas de la finca vienen en ED50. Para cruzarlas con el Catastro hay que pasarlas a
ETRS89, porque no son el mismo sistema: si no lo haces, la finca queda unos 235 m desplazada y
se cruza con parcelas que no son.
UTM reparte el territorio en husos de 6 grados de longitud. España va del huso 28 (Canarias) al 31
(Cataluña y Baleares), y el centro de la península es el 30. Cada huso solo es preciso para el
terreno que cae dentro de él.
La superficie no se puede calcular sobre coordenadas en grados, porque el área de un polígono en
grados no es una medida real. Hay dos formas correctas: en metros, usando la proyección UTM del

2

huso donde está el terreno, o directamente sobre el elipsoide (superficie geodésica). Las dos dan
resultados casi iguales.
El servicio del Catastro
Para pedir las parcelas que hay dentro de un rectángulo se usa esta dirección. Fíjate en que, con
EPSG::4258, el Catastro espera primero la latitud y después la longitud:
http://ovc.catastro.meh.es/INSPIRE/wfsCP.aspx?service=wfs&version=2&request=getfeature
&typenames=cp:CadastralParcel&srsname=EPSG::4258
&bbox=LAT_MIN,LON_MIN,LAT_MAX,LON_MAX
Para pedir una parcela concreta por su referencia catastral:
http://ovc.catastro.meh.es/INSPIRE/wfsCP.aspx?service=wfs&version=2&request=getfeature
&STOREDQUERIE_ID=GetParcel&srsname=EPSG::4258&refcat=27023A14100219
La respuesta es un XML (GML). De cada parcela (cp:CadastralParcel) te hacen falta tres datos:
cp:nationalCadastralReference, que es la referencia catastral; cp:areaValue, que es la superficie
que declara el Catastro en m²; y gml:posList, que son los vértices del polígono. Los vértices vienen
en pares de latitud y longitud, al revés de lo habitual, así que hay que darles la vuelta.
El Catastro devuelve casi siempre HTTP 200, incluso cuando algo falla, así que el código de estado
no basta. Esta tabla resume cómo interpretar cada respuesta:
Respuesta Significa Estado de la capa
FeatureCollection con parcelas Datos correctos ok
ExceptionReport con el texto «No records
founded»

No hay parcelas en esa zona vacio

Cualquier otro ExceptionReport, un código HTTP
distinto de 200, algo que no es XML o un tiempo
de espera agotado

El servicio ha fallado fallida

Cruzar la finca con las parcelas
La consulta por rectángulo devuelve todas las parcelas que tocan el rectángulo, aunque no toquen
la finca (piensa en una finca con forma de L). Hay que recortar cada parcela con el polígono exacto
de la finca y quedarse solo con la parte común.
Para cada parcela se piden dos porcentajes. El porcentaje de la finca es la superficie de la parte
común dividida entre la superficie de la finca, y suma 100 % entre todas las parcelas. El porcentaje
de la parcela es la superficie de la parte común dividida entre la superficie de la parcela entera, y
no suma 100 %: indica cuánto de cada parcela entra en la finca.
Datos de entrada dudosos
Si no se indica el sistema de coordenadas, rechaza la finca. No supongas uno. Si la geometría no
es válida (por ejemplo, porque su límite se cruza consigo mismo), recházala también y explica el
motivo. No intentes repararla automáticamente, porque cualquier reparación cambia la superficie
sin avisar.
5. El encargo
Es un caso ficticio construido sobre parcelas catastrales reales. Un propietario de Villalba de la
Sierra (Cuenca) quiere dar de alta su finca, «Los Pinarejos». Su límite, en EPSG:23030, es:
POLYGON ((577778.48 4455865.50, 578228.48 4455865.50, 578228.48 4456065.50, 578008.48
4456065.50, 578008.48 4456265.50, 577778.48 4456265.50, 577778.48 4455865.50))
Parte A. Responde con datos

3

Escribe un comando que calcule las respuestas y las guarde en resultados.json con exactamente el
formato que aparece más abajo. En RESULTADOS.md explica cómo las obtuviste y cómo las
comprobaste.
1. Superficie de la finca, en hectáreas.
2. Parcelas catastrales que ocupa la finca: referencia, hectáreas dentro, porcentaje de la finca y
porcentaje de la parcela. ¿Cuadra la suma con la pregunta 1?
3. Otras dos parcelas, por referencia catastral: 27023A14100219 (Lugo) y 38043A01700438
(Tenerife). Calcula su superficie a partir de la geometría y compárala con la que declara el
Catastro (cp:areaValue). En RESULTADOS.md explica brevemente la diferencia.
4. Una finca dudosa que nos llega por correo, sin más información. ¿La aceptarías?
POLYGON ((578000 4456000, 578300 4456300, 578300 4456000, 578000 4456300, 578000
4456000))
Formato de resultados.json:
{
&quot;superficie_ha&quot;: 0.0,
&quot;parcelas&quot;: [
{&quot;refcat&quot;: &quot;16255A5...&quot;, &quot;ha_dentro&quot;: 0.0, &quot;pct_finca&quot;: 0.0, &quot;pct_parcela&quot;: 0.0}
],
&quot;otras_parcelas&quot;: {
&quot;27023A14100219&quot;: {&quot;superficie_calculada_m2&quot;: 0.0, &quot;superficie_catastro_m2&quot;: 0.0},
&quot;38043A01700438&quot;: {&quot;superficie_calculada_m2&quot;: 0.0, &quot;superficie_catastro_m2&quot;: 0.0}
},
&quot;finca_dudosa&quot;: {&quot;aceptada&quot;: false, &quot;superficie_ha&quot;: null, &quot;motivo&quot;: &quot;...&quot;}
}
Parte B. La aplicación
Una aplicación mínima para dar de alta fincas y ver su análisis sobre un mapa. Comprobaremos la
API de forma automática, así que tiene que seguir este contrato:
Petición Qué hace Respuesta
POST /fincas
{&quot;nombre&quot;, &quot;geometria&quot; (WKT), &quot;crs&quot; (p.
ej. &quot;EPSG:23030&quot; o null)}

Valida, calcula superficie y
parcelas, y guarda la finca

201 con la finca (formato abajo).
4xx con {&quot;detail&quot;: &quot;mensaje&quot;} si la
entrada no es válida
GET /fincas Lista las fincas guardadas 200 con [{&quot;id&quot;, &quot;nombre&quot;,
&quot;superficie_ha&quot;}]

GET /fincas/{id} Detalle de una finca 200 con la finca, o 404 si no existe
Una finca tiene este formato: {&quot;id&quot;, &quot;nombre&quot;, &quot;superficie_ha&quot;, &quot;parcelas&quot;: [{&quot;refcat&quot;, &quot;ha_dentro&quot;,
&quot;pct_finca&quot;, &quot;pct_parcela&quot;}], &quot;capas&quot;: [{&quot;capa&quot;: &quot;catastro&quot;, &quot;estado&quot;: &quot;ok&quot; | &quot;vacio&quot; | &quot;fallida&quot;,
&quot;motivo&quot;}]}. Puedes añadir los campos que quieras.
Además, la aplicación tiene que cumplir esto:
- Debe funcionar con cualquier finca de España, con cualquier límite y sistema de coordenadas,
no solo con «Los Pinarejos». Pruébala con las fincas o parcelas que quieras.
- Si el Catastro falla, la finca se guarda igualmente, con la capa catastro en estado fallida y el
motivo. La dirección del Catastro se configura con la variable de entorno
CATASTRO_WFS_URL, que usaremos para simular fallos.
- Debe llevar tests de los casos principales, y que no dependan de que el Catastro real esté
funcionando.
- La interfaz es en React: formulario de alta, lista de fincas y un mapa (Leaflet o MapLibre) con
la finca y las parcelas recortadas. Los mensajes de error tienen que entenderse sin ser
informático.

4

Documentación
Entrega un README.md con los pasos para ejecutarlo, las decisiones que tomaste y por qué, las
limitaciones y lo que harías con más tiempo; RESULTADOS.md y resultados.json con la Parte A; y
AI_LOG.md, como se explica en el apartado 3.
6. Opcionales
Solo si te sobra tiempo. No hacerlos no resta puntos.
- Ejecutar el análisis en segundo plano, sin bloquear la API.
- Cruzar la finca con Red Natura 2000 (hay cartografía descargable en la web del MITECO).
- Integración continua que ejecute los tests.
7. Entrega
Sube tu trabajo a un repositorio público (GitHub, GitLab o similar) y responde al correo en el que
recibiste esta prueba con el enlace, antes de la fecha límite. Revisaremos el último commit anterior
a esa fecha.
Haz commits a medida que avances, porque queremos ver el historial. Trabaja como lo harías en
un equipo profesional: sigue los estándares habituales al hacer commits y al preparar el repositorio,
y recuerda que será público. Si algo no funciona, dilo en el README.
8. Cómo revisaremos tu entrega
Ejecutaremos tu aplicación siguiendo tu README y la comprobaremos de forma automática: las
respuestas de resultados.json, el contrato de la API, otras fincas distintas de la del enunciado y
cómo reacciona ante fallos simulados del Catastro. Después la revisaremos con ayuda de IA y
siempre con una persona, que es quien decide.
Valoramos, por este orden: que los resultados sean correctos y estén comprobados; que tu
explicación coincida con lo que hace tu código; el criterio con el que usas la IA; la claridad para el
usuario final; y cómo evolucionas a lo largo del historial de commits.