# Feature Specification: Pizzara — Sistema Inteligente de Captura y Análisis de Clases

**Feature Branch**: `[001-pizzara-spec]`

**Created**: 2026-08-29

**Status**: Draft

**Input**: User description: "Quiero definir la especificación completa del producto **Pizzara — Sistema Inteligente de Captura y Análisis de Clases**."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Iniciar y gestionar una sesión de clase (Priority: P1)

Como docente, quiero poder iniciar una sesión de clase al comienzo de la lección, realizar capturas de la pizarra durante la clase, pausar y reanudar según necesite, y finalizar la sesión al término de la clase, para que todo el contenido quede organizado y asociado a esa sesión específica.

**Why this priority**: Sin la capacidad de gestionar sesiones, el sistema no puede organizar las capturas de manera significativa, lo que haría imposible recuperar contenido específico de una clase en particular.

**Independent Test**: Puede verificarse creando una sesión, iniciándola, realizando varias capturas manuales, pausando, reanudando, realizando más capturas, finalizando la sesión y verificando que todas las capturas estén asociadas correctamente a esa sesión con las marcas de tiempo apropiadas.

**Acceptance Scenarios**:
1. **Given** que no existe una sesión activa, **When** el docente selecciona "Iniciar sesión", **Then** se crea una nueva sesión con timestamp de inicio y se muestra como activa
2. **Given** que existe una sesión activa, **When** el docente selecciona "Pausar sesión", **Then** la sesión entra en estado pausado y no se realizan capturas automáticas hasta que se reanude
3. **Given** que existe una sesión pausada, **When** el docente selecciona "Reanudar sesión", **Then** la sesión vuelve a estado activo y continúa asociando capturas a ella
4. **Given** que existe una sesión activa, **When** el docente selecciona "Finalizar sesión", **Then** la sesión se marca como completada con timestamp de finalización y ya no puede modificarse

### User Story 2 - Capturar y preservar contenido de pizarra (Priority: P2)

Como docente, quiero que el sistema capture imágenes de la pizarra tanto manualmente como automáticamente cuando detecte cambios significativos, preservando siempre la imagen original sin modificaciones destructivas, para asegurar que tengo acceso fiel al contenido original de la clase.

**Why this priority**: La captura confiable y preservación del contenido original son fundamentales para el valor del sistema; sin ellas, cualquier procesamiento posterior estaría basado en datos corruptos o perdidos.

**Independent Test**: Puede verificarse apuntando la cámara a una pizarra con contenido, desencadenando una captura manual y automática (simulando un cambio en la pizarra), y verificando que se guarden dos imágenes originales idénticas al momento de captura, además de sus versiones procesadas.

**Acceptance Scenarios**:
1. **Given** que la cámara está enfocada a una pizarra con contenido estático, **When** se activa la captura automática, **Then** solo se guarda una imagen cuando se detecta un cambio significativo en el contenido
2. **Given** que se realiza una captura, **Then** se preserva la imagen original sin aplicar compresión destructiva o alteraciones que dificulten la revisión humana posterior
3. **Given** que se realiza una captura, **Then** se crea un registro que asocia la imagen original con su versión procesada, texto OCR y metadatos de timestamp

### User Story 3 - Extraer y trabajar con texto mediante OCR (Priority: P3)

Como docente, quiero que el sistema extraiga texto de las capturas de pizarra mediante OCR, conservando el resultado junto con una medida de confianza cuando esté disponible, y diferenciando claramente entre contenido reconocido con certeza, contenido incierto y contenido no reconocido, para poder confiar en el texto extraído cuando sea confiable y revisar el original cuando haya dudas.

**Why this priority**: El OCR permite hacer buscable y analizable el contenido de la pizarra, pero su imperfectez requiere que el sistema sea transparente sobre su confiabilidad para evitar decisiones basadas en información errónea.

**Acceptance Scenarios**:
1. **Given** una captura con texto claro y legible, **When** se procesa con OCR, **Then** se extrae el texto con alta medida de confianza y se marca como "contenido detectado"
2. **Given** una captura con texto borroso o parcialmente oculto, **When** se procesa con OCR, **Then** se extrae lo que se puede reconocer con medida de confianza baja y se marca como "contenido incierto"
3. **Given** una captura con contenido no textual (dibujo, diagrama), **When** se procesa con OCR, **Then** no se extrae texto significativo y se marca apropiadamente como "contenido no reconocido"

### User Story 4 - Identificar y seguir al docente (Priority: P4)

Como docente, quiero poder registrar mi identidad en el sistema mediante reconocimiento facial (con alternativa manual si es necesario) y que durante la clase el sistema pueda seguir mi posición frente a la cámara para saber cuándo estoy presente y activo, para que el sistema pueda asociar mis acciones conmigo y proporcionar funcionalidades personalizadas.

**Why this priority**: La identificación del docente permite personalizar la experiencia (como entrenar gestos personales) y el seguimiento permite interpretar correctamente cuándo el docente está intentando interactuar con el sistema mediante gestos o comandos.

**Acceptance Scenarios**:
1. **Given** un docente no registrado, **When** pasa por el proceso de registro facial con suficientes ejemplos, **Then** su identidad se guarda y puede ser utilizada para reconocimiento futuro
2. **Given** un docente registrado, **When** se coloca frente a la cámara durante una sesión, **Then** el sistema lo identifica correctamente y asocia sus acciones a su perfil
3. **Given** que el docente sale temporalmente del campo visual de la cámara, **When** retorna, **Then** el sistema recupera el seguimiento sin requerir re-identificación completa

### User Story 5 - Controlar el sistema mediante gestos y comandos (Priority: P5)

Como docente, quiero poder configurar gestos personalizados para ejecutar comandos del sistema (como iniciar/pausar sesión, capturar manualmente) y tener la certeza de que estos mismos comandos pueden ejecutarse también mediante interfaz tradicional (botones, teclado) para asegurar que nunca quede bloqueado si falla el reconocimiento de gestos.

**Why this priority**: Los gestos ofrecen una forma natural de interactuar sin apartar la mirada de la pizarra, pero depender exclusivamente de ellos crea un punto único de fallo que debe evitarse mediante redundancia de mecanismos de entrada.

**Acceptance Scenarios**:
1. **Given** que un docente ha configurado un gesto para el comando "CAPTURAR", **When** realiza ese gesto frente a la cámara, **Then** se ejecuta la captura manual de la pizarra
2. **Given** que el sistema no puede reconocer gestos (por problemas de cámara o iluminación), **When** el docente necesita ejecutar un comando, **Then** puede hacerlo igualmente mediante botones de interfaz o atajos de teclado
3. **Given** que un docente quiere cambiar el gesto asociado a un comando, **When** accede a la configuración de gestos y selecciona un nuevo gesto para ese comando, **Then** el nuevo gesto se asocia correctamente y el anterior deja de funcionar para ese comando

### User Story 6 - Generar informes y resúmenes de sesiones (Priority: P6)

Como docente, quiero que al finalizar una sesión el sistema genere un informe que muestre qué se cubrió en la clase, incluyendo contenido reconocido, estadísticas básicas y un resumen comprensible, para poder revisarlo posteriormente o compartirlo con estudiantes que necesiten ponerse al día.

**Why this priority**: Los informes y resúmenes convierten las capturas brutas en información útil y accionable, extrayendo valor de las sesiones grabadas más allá de simples imágenes.

**Acceptance Scenarios**:
1. **Given** una sesión finalizada con múltiples capturas y resultados OCR, **When** se solicita generar un informe, **Then** se produce un documento que incluye docente, fecha, duración, cantidad de capturas, cronología de eventos, contenido OCR consolidado y estadísticas básicas
2. **Given** que existen incertidumbres en el OCR de ciertas capturas, **When** se genera el resumen, **Then** se indica claramente qué partes se basan en reconocimiento confiable y qué partes requieren revisión del original
3. **Given** una sesión con contenido mixto (texto, números, diagramas), **When** se genera el resumen, **Then** se preserva la estructura espacial y relacional del contenido cuando sea posible

### User Story 7 - Revisar y corregir resultados automáticos (Priority: P7)

Como docente, quiero poder revisar las capturas realizadas por el sistema, los resultados de OCR y otras interpretaciones automáticas, y corregir cualquier error que encuentre, para asegurar que el contenido final reflejado en informes y resúmenes sea preciso y confiable.

**Why this priority**: Ningún sistema de reconocimiento es perfecto, y la capacidad humana para corregir errores es esencial para mantener la confianza en el sistema, especialmente en contextos educativos donde la precisión es crítica.

**Acceptance Scenarios**:
1. **Given** una captura con resultado OCR que contiene errores, **When** el docente accede al modo de revisión y corrige el texto reconocido, **Then** se guarda la corrección y se utiliza en lugar del OCR original para informes posteriores
2. **Given** una captura donde el sistema falló en reconocer un elemento importante, **When** el docente marca el área como requiring manual review, **Then** se preserva esa indicación para futuras generaciones de informes
3. **Given** que se han realizado correcciones a resultados OCR, **When** se genera un nuevo informe de la sesión, **Then** refleja las correcciones humanas realizadas

### User Story 8 - Entrenamiento colaborativo entre docentes (Priority: P8)

Como docente en una institución educativa, quiero poder contribuir con mis ejemplos de gestos o configuraciones a un conocimiento compartido que beneficie a otros docentes de mi escuela, manteniendo el control sobre qué información comparto y qué manten privado, para que colectivamente podamos mejorar la efectividad del sistema sin comprometer la privacidad individual.

**Why this priority**: El valor colectivo de múltiples docentes entrenando al sistema puede superar significativamente lo que cualquiera podría lograr individualmente, pero esto debe hacerse respetando límites de privacidad y autonomía personal.

**Acceptance Scenarios**:
1. **Given** que un docente ha entrenado con éxito un gesto personalizado, **When** elige compartir ese modelo de gesto con el conocimiento compartido de la institución, **Then** otros docentes pueden adoptarlo o usarlo como punto de partida para su propio entrenamiento
2. **Given** que un docente prefiere mantener ciertos aspectos de su entrenamiento privados, **When** configura sus preferencias de privacidad, **Then** esos elementos no se comparten en el conocimiento colaborativo sin su consentimiento explícito
3. **Given** que el conocimiento compartido se ha enriquecido con aportes de múltiples docentes, **When** un nuevo docente se registra en el sistema, **Then** puede beneficiarse de modelos pre-entrenados o configuraciones probadas por colegas

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST permitir crear, iniciar, pausar, reanudar y finalizar sesiones de clase
- **FR-002**: El sistema MUST capturar imágenes de la pizarra tanto mediante trigger manual como detección automática de cambios significativos
- **FR-003**: El sistema MUST preservar sin modificaciones destructivas todas las imágenes originales capturadas
- **FR-004**: El sistema MUST asociar temporalmente cada captura con la sesión activa en el momento de la captura
- **FR-005**: El sistema MUST extraer texto de las capturas mediante OCR y conservar el resultado junto con medida de confianza cuando esté disponible
- **FR-006**: El sistema MUST diferenciar entre contenido detectado (alta confianza), contenido incierto (confianza media/baja) y contenido no reconocido en los resultados de OCR
- **FR-007**: El sistema MUST permitir el registro de identidad de docentes mediante reconocimiento facial con alternativa de entrada manual
- **FR-008**: El sistema MUST seguir la posición del docente frente a la cámara durante sesiones activas cuando sea posible
- **FR-009**: El sistema MUST permitir a los docentes configurar gestos personalizados para ejecutar comandos del sistema
- **FR-010**: El sistema MUST asegurar que cada comando ejecutable por gesto también pueda ejecutarse mediante interfaz convencional (botón, teclado)
- **FR-011**: El sistema MUST generar informes de sesiones que incluyan docente, fecha, duración, cantidad de capturas, cronología, contenido OCR, capturas relevantes, estadísticas básicas y resumen del contenido
- **FR-012**: El sistema MUST permitir a los docentes revisar capturas y resultados automáticos, y aplicar correcciones humanas que sobrescriban las interpretaciones automáticas en informes futuros
- **FR-013**: El sistema MUST contemplar entrenamiento colaborativo entre docentes de una misma institución respetando controles de privacidad individuales
- **FR-014**: El sistema MUST continuar siendo utilizable para funciones críticas (iniciar/pausar/finalizar sesión, captura manual) incluso cuando fallen componentes de IA como reconocimiento facial, tracking o gestos
- **FR-015**: El sistema MUST minimizar la recopilación de información innecesaria y priorizar el almacenamiento y procesamiento local cuando sea técnicamente razonable

### Key Entities *(include if feature involves data)*

- **SesionClase**: Representa una instancia específica de uso del sistema durante una clase. Contiene: timestamp de inicio, timestamp de finalización, duración calculada, docente asociado, lista de capturas, resultados de procesamiento, eventos relevantes (pausas, reanudaciones, etc.)
- **Captura**: Representa una imagen tomada de la pizarra en un momento específico. Contiene: referencia a imagen original, referencia a imagen procesada, resultado OCR, medida de confianza OCR, timestamp, asociada a una SesionClase
- **ResultadoOCR**: Representa el output del procesamiento OCR sobre una captura. Contiene: texto reconocido, medida de confianza, clasificación de contenido (detectado/incierto/no reconocido), metadatos de procesamiento
- **PerfilDocente**: Representa la identidad y preferencias de un docente en el sistema. Contiene: datos de registro facial (o alternativa), comandos activos, gestos asociados a comandos, preferencias de captura, preferencias de interacción, configuraciones de privacidad
- **GestoPersonalizado**: Representa un gesto específico asociado a un comando por un docente. Contiene: descripción del gesto, comando asociado, umbral de detección, datos de entrenamiento utilizados
- **ConocimientoCompartido**: Representa modelos, configuraciones o ejemplos aportados por docentes para beneficio colectivo. Contiene: tipo de recurso (gesto, configuración, etc.), origen (docente que lo aportó), metadatos de validación, licencia de uso

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El 95% de las sesiones iniciadas por docentes pueden completarse exitosamente (desde inicio hasta finalización) sin pérdida de datos de captura
- **SC-002**: El 90% de las capturas realizadas en condiciones de iluminación estándar de aula producen resultados OCR con medida de confianza > 0.8 para texto claro y legible
- **SC-003**: Los docentes pueden recuperar y revisar el contenido de cualquier sesión específica en menos de 30 segundos desde que acceden al sistema
- **SC-004**: Cuando un docente corrige manualmente un error de OCR, ese cambio se refleja en el 100% de los informes y resúmenes generados posteriormente para esa sesión
- **SC-005**: El sistema mantiene funcionalidad crítica (inicio/pausa/finalización de sesión, captura manual) en el 99% de los casos cuando fallan componentes de IA individuales (reconocimiento facial, tracking, gestos)
- **SC-006**: El 80% de los docentes pueden completar su registro inicial y configuración básica de gestos en menos de 5 minutos sin asistencia técnica

## Assumptions

- Se asume que el hardware de cámara disponible cumple con especificaciones mínimas de resolución (720p) y frecuencia de cuadro (15 fps) suficientes para capturar contenido de pizarra legible
- Se asume que las condiciones típicas de aula incluyen iluminación adecuada para lectura de pizarra, aunque puede haber variaciones que afecten al OCR y al tracking
- Se asume que los docentes tienen capacidades motoras y visuales típicas para interactuar con el sistema mediante gestos frente a una cámara
- Se asume que el contenido típico de pizarra incluye texto manuscrito, números, símbolos básicos y diagramas simples, pero no necessarily contenido altamente artístico o técnico especializado
- Se asume que las instituciones educativas disponen de almacenamiento local suficiente para retener semanas o meses de sesiones de clase según sus políticas de retención
- Se asume que existen alternativas libres y open source adecuadas para las componentes de IA requeridas (OCR, detección facial, tracking) que puedan ejecutarse en hardware de consumo sin requerir GPU especializada
- Se asume que el sistema no necesita integrarse con sistemas escolares existentes (como plataformas de gestión educativa) para su funcionamiento básico, aunque dicha integración podría considerarse en fases futuras