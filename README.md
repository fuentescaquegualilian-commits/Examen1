# Plataforma Inteligente de Atención de Emergencias Vehiculares - Backend limpio

Backend en **FastAPI + PostgreSQL** con IA simulada orientada a casos de uso.

## Qué incluye
- autenticación JWT
- registro de clientes, talleres, técnicos y vehículos
- creación de incidentes con texto, audio, imágenes y geolocalización
- IA orientada a casos para detectar:
  - problema de batería
  - pinchazo de llanta
  - accidente leve
  - situación ambigua
- prioridad automática
- sugerencia de servicio y talleres candidatos
- historial, pagos, comisión y notificaciones internas

## Enfoque de IA de esta versión
Esta versión **ya no usa Whisper ni OpenCV**. La IA está basada en reglas de negocio y heurísticas para una demo estable y fácil de desplegar.

La simulación combina:
- texto ingresado por el usuario
- nombre de los archivos de audio/imagen como pista contextual
- ubicación de referencia
- cantidad de imágenes
- reglas de prioridad y recomendación

## Casos cubiertos
### Caso 1: batería
Entrada típica:
- ubicación en estacionamiento
- audio/texto indicando que el auto no enciende
- foto del tablero

Salida esperada:
- categoría `BATTERY`
- prioridad `MEDIUM`
- servicio recomendado `auxilio electrico`

### Caso 2: llanta
Entrada típica:
- foto de llanta dañada
- ubicación en carretera

Salida esperada:
- categoría `TIRE`
- nivel `leve`
- prioridad `MEDIUM`
- servicio recomendado `servicio movil de llantas`

### Caso 3: accidente leve
Entrada típica:
- múltiples fotos
- audio/texto indicando choque

Salida esperada:
- categoría `ACCIDENT`
- prioridad `HIGH`
- servicio recomendado `remolque y reparacion de colision`

### Caso 4: situación ambigua
Salida esperada:
- categoría `OTHER`
- `requires_more_info = true`
- `requires_manual_review = true`

## Instalación rápida
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# o venv\Scripts\activate en Windows
pip install -r requirements.txt
cp .env.example .env
```

## Ejecutar
```bash
uvicorn app.main:app --reload
```

## Base de datos con Docker
```bash
docker compose up -d
```

## Nota sobre talleres
Para una mejor asignación, registra especialidades separadas por comas, por ejemplo:
- `bateria,auxilio_electrico`
- `llantas,servicio_movil`
- `choque,remolque`
- `llaves,cerrajeria`
- `motor,mecanica_general`

## Archivos clave
- `app/services/ai_service.py`
- `app/services/assignment_service.py`
- `app/routers/incidents.py`
- `app/models/entities.py`
