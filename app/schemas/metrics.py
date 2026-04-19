from app.schemas.common import ORMBase


class MetricOut(ORMBase):
    id: int
    name: str
    value: float
    metadata_json: str | None = None
