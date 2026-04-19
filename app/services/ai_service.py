from __future__ import annotations

from pathlib import Path
from typing import Any
import re

from app.models.enums import IncidentCategory, PriorityLevel

BATTERY_KEYWORDS = [
    'bateria', 'batería', 'battery', 'no arranca', 'no enciende', 'no responde', 'sin corriente',
    'corriente', 'arranque', 'auxilio', 'cables', 'tablero', 'luces del tablero', 'no da contacto'
]
TIRE_KEYWORDS = [
    'llanta', 'pinchazo', 'pinchada', 'neumatico', 'neumático', 'tire', 'rueda', 'reventó', 'revento',
    'desinflada', 'se bajó la llanta', 'se bajo la llanta'
]
ACCIDENT_KEYWORDS = [
    'choque', 'colision', 'colisión', 'accidente', 'golpe', 'impacto', 'parachoques', 'abollado',
    'abolladura', 'me chocaron', 'choqué', 'choque leve'
]
ENGINE_KEYWORDS = [
    'motor', 'humo', 'falla', 'vibracion', 'vibración', 'aceite', 'ruido', 'explosion', 'explosión',
    'olor a quemado'
]
KEYS_KEYWORDS = [
    'llave', 'llaves', 'cerró', 'cerro', 'cerrado', 'adentro', 'perdí la llave', 'perdi la llave',
    'dejé la llave dentro', 'deje la llave dentro'
]
OVERHEATING_KEYWORDS = [
    'calentamiento', 'temperatura', 'radiador', 'sobrecalentamiento', 'recalienta', 'calienta', 'vapor'
]
HIGH_PRIORITY_TERMS = [
    'herido', 'heridos', 'fuego', 'incendio', 'volcado', 'sangre', 'gasolina', 'fuga', 'humo intenso'
]


def _normalize(text: str | None) -> str:
    if not text:
        return ''
    text = text.lower().strip()
    return re.sub(r'\s+', ' ', text)


def _filename_clues(path: str | None) -> list[str]:
    if not path:
        return []
    name = Path(path).name.lower().replace('-', ' ').replace('_', ' ')
    return [name]


def transcribe_audio(audio_path: str | None, additional_text: str | None = None) -> str:
    combined_hint = ' '.join(_filename_clues(audio_path) + [_normalize(additional_text)])
    if any(k in combined_hint for k in BATTERY_KEYWORDS):
        return 'el auto no responde y no enciende; posible problema de batería'
    if any(k in combined_hint for k in TIRE_KEYWORDS):
        return 'la llanta está pinchada y el vehículo quedó inmovilizado'
    if any(k in combined_hint for k in ACCIDENT_KEYWORDS):
        return 'el usuario reporta un choque leve con daños visibles'
    if any(k in combined_hint for k in KEYS_KEYWORDS):
        return 'el usuario indica que perdió la llave o la dejó dentro del vehículo'
    if any(k in combined_hint for k in OVERHEATING_KEYWORDS):
        return 'el vehículo presenta sobrecalentamiento y temperatura alta'
    if any(k in combined_hint for k in ENGINE_KEYWORDS):
        return 'el usuario reporta falla de motor o ruido extraño'
    if additional_text:
        return additional_text.strip()
    if audio_path:
        return f'audio recibido: {Path(audio_path).name}'
    return 'sin transcripción disponible'


def _analyze_single_image(image_path: str) -> dict[str, Any]:
    result: dict[str, Any] = {
        'image_valid': bool(image_path),
        'possible_dashboard': False,
        'possible_tire_damage': False,
        'possible_visible_damage': False,
        'observations': [],
    }
    clues = ' '.join(_filename_clues(image_path))
    if not image_path:
        result['observations'].append('imagen no disponible')
        return result

    if any(k in clues for k in ['tablero', 'dashboard', 'bateria', 'battery', 'panel']):
        result['possible_dashboard'] = True
        result['observations'].append('posible tablero visible por heurística del archivo')
    if any(k in clues for k in ['llanta', 'tire', 'rueda', 'pinch', 'neumatico', 'neumático']):
        result['possible_tire_damage'] = True
        result['observations'].append('posible llanta dañada por heurística del archivo')
    if any(k in clues for k in ['choque', 'accidente', 'golpe', 'damage', 'daño', 'parachoques', 'aboll']):
        result['possible_visible_damage'] = True
        result['observations'].append('posible daño visible exterior por heurística del archivo')
    if not result['observations']:
        result['observations'].append('imagen recibida para revisión manual')
    return result


def analyze_images(image_paths: list[str]) -> dict[str, Any]:
    if not image_paths:
        return {
            'count': 0,
            'possible_dashboard': False,
            'possible_tire_damage': False,
            'possible_visible_damage': False,
            'observations': ['sin imágenes para análisis'],
        }
    all_results = [_analyze_single_image(path) for path in image_paths if path]
    observations: list[str] = []
    for item in all_results:
        observations.extend(item['observations'])
    return {
        'count': len(all_results),
        'possible_dashboard': any(r['possible_dashboard'] for r in all_results),
        'possible_tire_damage': any(r['possible_tire_damage'] for r in all_results),
        'possible_visible_damage': any(r['possible_visible_damage'] for r in all_results),
        'observations': observations,
    }


def _keyword_score(text: str, keywords: list[str]) -> int:
    score = 0
    for kw in keywords:
        if kw in text:
            score += 2 if ' ' in kw else 1
    return score


def infer_context(address_reference: str | None, latitude: float | None, longitude: float | None) -> dict[str, Any]:
    location_text = _normalize(address_reference)
    return {
        'is_highway': any(term in location_text for term in ['carretera', 'ruta', 'autopista', 'tramo']),
        'is_parking': any(term in location_text for term in ['estacionamiento', 'parqueo', 'parking']),
        'has_location': latitude is not None and longitude is not None,
        'location_text': location_text,
    }


def classify_incident(
    user_text: str | None,
    audio_text: str | None,
    image_analysis: dict[str, Any],
    location_context: dict[str, Any],
) -> dict[str, Any]:
    combined = _normalize(f'{user_text or ""} {audio_text or ""} {location_context.get("location_text", "")}')

    scores = {
        IncidentCategory.BATTERY: _keyword_score(combined, BATTERY_KEYWORDS),
        IncidentCategory.TIRE: _keyword_score(combined, TIRE_KEYWORDS),
        IncidentCategory.ACCIDENT: _keyword_score(combined, ACCIDENT_KEYWORDS),
        IncidentCategory.ENGINE: _keyword_score(combined, ENGINE_KEYWORDS),
        IncidentCategory.KEYS: _keyword_score(combined, KEYS_KEYWORDS),
        IncidentCategory.OVERHEATING: _keyword_score(combined, OVERHEATING_KEYWORDS),
        IncidentCategory.OTHER: 0,
    }

    # Refuerzo por imágenes y contexto según casos de uso definidos.
    if image_analysis.get('possible_dashboard'):
        scores[IncidentCategory.BATTERY] += 2
    if image_analysis.get('possible_tire_damage'):
        scores[IncidentCategory.TIRE] += 2
    if image_analysis.get('possible_visible_damage'):
        scores[IncidentCategory.ACCIDENT] += 2
    if image_analysis.get('count', 0) >= 2 and image_analysis.get('possible_visible_damage'):
        scores[IncidentCategory.ACCIDENT] += 1

    if location_context.get('is_parking'):
        scores[IncidentCategory.BATTERY] += 1
    if location_context.get('is_highway'):
        scores[IncidentCategory.TIRE] += 1
        scores[IncidentCategory.ACCIDENT] += 1

    if any(term in combined for term in ['llave', 'llaves']) and any(term in combined for term in ['adentro', 'cerrado', 'cerró', 'cerro']):
        scores[IncidentCategory.KEYS] += 3
    if any(term in combined for term in ['temperatura', 'radiador', 'recalienta', 'calienta']) and 'motor' in combined:
        scores[IncidentCategory.OVERHEATING] += 3

    ordered = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best_category, top1 = ordered[0]
    top2 = ordered[1][1] if len(ordered) > 1 else 0
    uncertain = top1 == 0 or (top1 - top2 <= 1 and top1 < 3)

    if uncertain:
        return {
            'category': IncidentCategory.OTHER,
            'confidence': 0.35,
            'scores': {key.value: value for key, value in scores.items()},
            'is_uncertain': True,
        }

    confidence = min(0.55 + (top1 * 0.08), 0.95)
    return {
        'category': best_category,
        'confidence': round(confidence, 2),
        'scores': {key.value: value for key, value in scores.items()},
        'is_uncertain': False,
    }


def calculate_priority(category: IncidentCategory, context_text: str, image_analysis: dict[str, Any]) -> PriorityLevel:
    blob = _normalize(context_text)
    if category == IncidentCategory.ACCIDENT:
        if any(term in blob for term in HIGH_PRIORITY_TERMS):
            return PriorityLevel.CRITICAL
        return PriorityLevel.HIGH
    if category in [IncidentCategory.ENGINE, IncidentCategory.OVERHEATING]:
        return PriorityLevel.HIGH
    if category == IncidentCategory.TIRE:
        return PriorityLevel.MEDIUM
    if category in [IncidentCategory.BATTERY, IncidentCategory.KEYS]:
        return PriorityLevel.MEDIUM
    if image_analysis.get('possible_visible_damage'):
        return PriorityLevel.MEDIUM
    return PriorityLevel.LOW


def determine_incident_level(category: IncidentCategory, is_uncertain: bool) -> str:
    if is_uncertain:
        return 'incierto'
    if category == IncidentCategory.ACCIDENT:
        return 'alto'
    if category == IncidentCategory.TIRE:
        return 'leve'
    if category in [IncidentCategory.BATTERY, IncidentCategory.KEYS]:
        return 'moderado'
    if category in [IncidentCategory.ENGINE, IncidentCategory.OVERHEATING]:
        return 'alto'
    return 'moderado'


def recommend_service(category: IncidentCategory, is_uncertain: bool) -> tuple[str, list[str]]:
    if is_uncertain:
        return 'revision manual', ['revision_manual']
    if category == IncidentCategory.BATTERY:
        return 'auxilio electrico', ['bateria', 'auxilio_electrico']
    if category == IncidentCategory.TIRE:
        return 'servicio movil de llantas', ['llantas', 'servicio_movil']
    if category == IncidentCategory.ACCIDENT:
        return 'remolque y reparacion de colision', ['choque', 'remolque']
    if category in [IncidentCategory.ENGINE, IncidentCategory.OVERHEATING]:
        return 'diagnostico mecanico', ['motor', 'mecanica_general']
    if category == IncidentCategory.KEYS:
        return 'cerrajeria vehicular', ['llaves', 'cerrajeria']
    return 'revision manual', ['revision_manual']


def clarification_message(is_uncertain: bool) -> str | None:
    if is_uncertain:
        return (
            'No fue posible identificar claramente el incidente. '
            'Envía una foto más clara, más detalle por texto o un nuevo audio.'
        )
    return None


def summarize_incident(
    category: IncidentCategory,
    priority: PriorityLevel,
    incident_level: str,
    transcription: str,
    image_analysis: dict[str, Any],
    address_reference: str | None,
    recommended_service: str,
    is_uncertain: bool,
) -> str:
    observations = ', '.join(image_analysis.get('observations', [])) or 'sin hallazgos visuales relevantes'
    if is_uncertain:
        return (
            'Información insuficiente o ambigua. '
            f'Ubicación de referencia: {address_reference or "sin referencia"}. '
            f'Se recomienda {recommended_service} y revisión manual. '
            f'Observaciones visuales: {observations}.'
        )

    return (
        f'Ficha automática del incidente: categoría={category.value}, prioridad={priority.value}, '
        f'nivel={incident_level}, ubicación={address_reference or "sin referencia"}, '
        f'transcripción/descripción={transcription}, observaciones_visuales={observations}, '
        f'servicio_recomendado={recommended_service}.'
    )


def next_action(category: IncidentCategory, is_uncertain: bool) -> str:
    if is_uncertain:
        return 'Solicitar más información y habilitar intervención manual'
    if category == IncidentCategory.BATTERY:
        return 'Asignar taller con servicio de auxilio eléctrico'
    if category == IncidentCategory.TIRE:
        return 'Sugerir talleres cercanos con servicio móvil'
    if category == IncidentCategory.ACCIDENT:
        return 'Sugerir talleres con capacidad de remolque'
    if category in [IncidentCategory.ENGINE, IncidentCategory.OVERHEATING]:
        return 'Asignar taller mecánico con diagnóstico prioritario'
    if category == IncidentCategory.KEYS:
        return 'Asignar proveedor con apertura o cerrajería vehicular'
    return 'Asignar revisión general'


def run_ai_pipeline(
    additional_text: str | None,
    audio_path: str | None,
    image_paths: list[str],
    address_reference: str | None,
    latitude: float | None,
    longitude: float | None,
) -> dict[str, Any]:
    transcription = transcribe_audio(audio_path, additional_text)
    image_analysis = analyze_images(image_paths)
    location_context = infer_context(address_reference, latitude, longitude)
    classification = classify_incident(additional_text, transcription, image_analysis, location_context)

    category: IncidentCategory = classification['category']
    is_uncertain = bool(classification.get('is_uncertain', False))
    image_observations = ' '.join(image_analysis.get('observations', []))
    context_blob = f'{additional_text or ""} {transcription or ""} {address_reference or ""} {image_observations}'
    priority = calculate_priority(category, context_blob, image_analysis)
    incident_level = determine_incident_level(category, is_uncertain)
    recommended_service, recommended_tags = recommend_service(category, is_uncertain)
    summary = summarize_incident(
        category=category,
        priority=priority,
        incident_level=incident_level,
        transcription=transcription,
        image_analysis=image_analysis,
        address_reference=address_reference,
        recommended_service=recommended_service,
        is_uncertain=is_uncertain,
    )

    return {
        'transcription': transcription,
        'category': category,
        'priority': priority,
        'incident_level': incident_level,
        'confidence': classification.get('confidence', 0.35),
        'requires_more_info': is_uncertain,
        'requires_manual_review': is_uncertain,
        'recommended_service': recommended_service,
        'recommended_workshop_tags': recommended_tags,
        'visual_findings': image_analysis.get('observations', []),
        'visible_damage': '; '.join(image_analysis.get('observations', [])),
        'summary': summary,
        'next_action': next_action(category, is_uncertain),
        'clarification_message': clarification_message(is_uncertain),
        'scores': classification.get('scores', {}),
    }
