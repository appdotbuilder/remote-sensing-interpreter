from sqlmodel import SQLModel, Field, Relationship, JSON, Column
from datetime import datetime
from typing import Optional, List, Dict, Any
from decimal import Decimal
from enum import Enum


# Enums for controlled vocabularies
class DataSourceType(str, Enum):
    SATELLITE = "satellite"
    AERIAL = "aerial"
    GEOTIFF = "geotiff"
    WMS = "wms"


class InterpretationTaskType(str, Enum):
    LAND_COVER_CLASSIFICATION = "land_cover_classification"
    OBJECT_DETECTION = "object_detection"
    CHANGE_DETECTION = "change_detection"
    SEMANTIC_SEGMENTATION = "semantic_segmentation"


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class OutputFormat(str, Enum):
    SHP = "shp"
    GEOTIFF = "geotiff"
    JSON = "json"


# Persistent models (stored in database)
class User(SQLModel, table=True):
    __tablename__ = "users"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(max_length=100, unique=True)
    email: str = Field(max_length=255, unique=True, regex=r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
    full_name: str = Field(max_length=255)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = Field(default=None)

    # Relationships
    projects: List["Project"] = Relationship(back_populates="owner")
    interpretation_jobs: List["InterpretationJob"] = Relationship(back_populates="user")


class Project(SQLModel, table=True):
    __tablename__ = "projects"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=200)
    description: str = Field(default="", max_length=1000)
    owner_id: int = Field(foreign_key="users.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default=None)
    is_active: bool = Field(default=True)

    # Project boundaries (GeoJSON)
    boundary_geojson: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))

    # Project metadata
    project_metadata: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))

    # Relationships
    owner: User = Relationship(back_populates="projects")
    datasets: List["Dataset"] = Relationship(back_populates="project")
    interpretation_jobs: List["InterpretationJob"] = Relationship(back_populates="project")


class Dataset(SQLModel, table=True):
    __tablename__ = "datasets"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=200)
    description: str = Field(default="", max_length=1000)
    project_id: int = Field(foreign_key="projects.id")

    # Data source information
    source_type: DataSourceType
    source_url: Optional[str] = Field(default=None, max_length=500)
    file_path: Optional[str] = Field(default=None, max_length=500)

    # Spatial and temporal metadata
    bbox_geojson: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    coordinate_system: Optional[str] = Field(default=None, max_length=100)  # EPSG code
    acquisition_date: Optional[datetime] = Field(default=None)
    resolution_meters: Optional[Decimal] = Field(default=None, decimal_places=2)

    # Technical metadata
    bands_info: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))  # Band information
    file_size_bytes: Optional[int] = Field(default=None)
    checksum: Optional[str] = Field(default=None, max_length=64)

    # Status and timestamps
    is_processed: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default=None)

    # Relationships
    project: Project = Relationship(back_populates="datasets")
    interpretation_jobs: List["InterpretationJob"] = Relationship(back_populates="input_dataset")


class InterpretationModel(SQLModel, table=True):
    __tablename__ = "interpretation_models"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=200, unique=True)
    description: str = Field(default="", max_length=1000)
    version: str = Field(max_length=50)

    # Model capabilities
    supported_tasks: List[str] = Field(
        default_factory=list, sa_column=Column(JSON)
    )  # List of InterpretationTaskType values
    supported_input_formats: List[str] = Field(default_factory=list, sa_column=Column(JSON))
    supported_output_formats: List[str] = Field(default_factory=list, sa_column=Column(JSON))

    # Model configuration
    model_path: str = Field(max_length=500)
    config_parameters: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    hardware_requirements: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))

    # Model metadata
    training_info: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    performance_metrics: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))

    # Status
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default=None)

    # Relationships
    interpretation_jobs: List["InterpretationJob"] = Relationship(back_populates="model")


class InterpretationJob(SQLModel, table=True):
    __tablename__ = "interpretation_jobs"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=200)
    description: str = Field(default="", max_length=1000)

    # Foreign keys
    user_id: int = Field(foreign_key="users.id")
    project_id: int = Field(foreign_key="projects.id")
    input_dataset_id: int = Field(foreign_key="datasets.id")
    model_id: int = Field(foreign_key="interpretation_models.id")

    # Job configuration
    task_type: InterpretationTaskType
    output_format: OutputFormat
    processing_parameters: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))

    # Processing area (optional subset)
    processing_area_geojson: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))

    # Job status and timing
    status: ProcessingStatus = Field(default=ProcessingStatus.PENDING)
    started_at: Optional[datetime] = Field(default=None)
    completed_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Progress tracking
    progress_percentage: Decimal = Field(default=Decimal("0"), decimal_places=2)
    current_step: Optional[str] = Field(default=None, max_length=200)

    # Error handling
    error_message: Optional[str] = Field(default=None, max_length=1000)
    retry_count: int = Field(default=0)

    # Resource usage
    processing_time_seconds: Optional[Decimal] = Field(default=None, decimal_places=2)
    memory_usage_mb: Optional[int] = Field(default=None)

    # Relationships
    user: User = Relationship(back_populates="interpretation_jobs")
    project: Project = Relationship(back_populates="interpretation_jobs")
    input_dataset: Dataset = Relationship(back_populates="interpretation_jobs")
    model: InterpretationModel = Relationship(back_populates="interpretation_jobs")
    results: List["InterpretationResult"] = Relationship(back_populates="job")


class InterpretationResult(SQLModel, table=True):
    __tablename__ = "interpretation_results"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    job_id: int = Field(foreign_key="interpretation_jobs.id")

    # Result metadata
    result_name: str = Field(max_length=200)
    result_type: str = Field(max_length=100)  # e.g., "classification_map", "detection_polygons"
    output_format: OutputFormat

    # File information
    file_path: str = Field(max_length=500)
    file_size_bytes: int
    checksum: str = Field(max_length=64)

    # Spatial metadata
    bbox_geojson: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    coordinate_system: Optional[str] = Field(default=None, max_length=100)

    # Result statistics and quality metrics
    statistics: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    quality_metrics: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))

    # Visualization settings
    visualization_config: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    job: InterpretationJob = Relationship(back_populates="results")


class LandCoverClass(SQLModel, table=True):
    __tablename__ = "land_cover_classes"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=100, unique=True)
    description: str = Field(default="", max_length=500)
    code: int = Field(unique=True)  # Numeric code for the class
    color_hex: str = Field(max_length=7)  # Color for visualization (#RRGGBB)
    parent_class_id: Optional[int] = Field(default=None, foreign_key="land_cover_classes.id")

    # Class hierarchy
    level: int = Field(default=1)  # Hierarchy level (1=top level, 2=sub-class, etc.)

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = Field(default=True)

    # Self-referential relationship for hierarchical classes
    parent_class: Optional["LandCoverClass"] = Relationship(
        back_populates="child_classes", sa_relationship_kwargs={"remote_side": "LandCoverClass.id"}
    )
    child_classes: List["LandCoverClass"] = Relationship(back_populates="parent_class")


class AnalyticsDashboard(SQLModel, table=True):
    __tablename__ = "analytics_dashboards"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=200)
    description: str = Field(default="", max_length=1000)
    project_id: int = Field(foreign_key="projects.id")

    # Dashboard configuration
    layout_config: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    chart_configs: List[Dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON))

    # Data source configuration
    data_sources: List[int] = Field(default_factory=list, sa_column=Column(JSON))  # Result IDs

    # Dashboard settings
    refresh_interval_minutes: int = Field(default=60)
    is_public: bool = Field(default=False)

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default=None)

    # Relationships
    project: Project = Relationship()


# Non-persistent schemas (for validation, forms, API requests/responses)
class UserCreate(SQLModel, table=False):
    username: str = Field(max_length=100)
    email: str = Field(max_length=255)
    full_name: str = Field(max_length=255)


class UserUpdate(SQLModel, table=False):
    username: Optional[str] = Field(default=None, max_length=100)
    email: Optional[str] = Field(default=None, max_length=255)
    full_name: Optional[str] = Field(default=None, max_length=255)
    is_active: Optional[bool] = Field(default=None)


class ProjectCreate(SQLModel, table=False):
    name: str = Field(max_length=200)
    description: str = Field(default="", max_length=1000)
    boundary_geojson: Optional[Dict[str, Any]] = Field(default=None)
    project_metadata: Dict[str, Any] = Field(default_factory=dict)


class ProjectUpdate(SQLModel, table=False):
    name: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    boundary_geojson: Optional[Dict[str, Any]] = Field(default=None)
    project_metadata: Optional[Dict[str, Any]] = Field(default=None)
    is_active: Optional[bool] = Field(default=None)


class DatasetCreate(SQLModel, table=False):
    name: str = Field(max_length=200)
    description: str = Field(default="", max_length=1000)
    source_type: DataSourceType
    source_url: Optional[str] = Field(default=None, max_length=500)
    file_path: Optional[str] = Field(default=None, max_length=500)
    coordinate_system: Optional[str] = Field(default=None, max_length=100)
    acquisition_date: Optional[datetime] = Field(default=None)
    bands_info: Dict[str, Any] = Field(default_factory=dict)


class DatasetUpdate(SQLModel, table=False):
    name: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    bbox_geojson: Optional[Dict[str, Any]] = Field(default=None)
    resolution_meters: Optional[Decimal] = Field(default=None, decimal_places=2)
    is_processed: Optional[bool] = Field(default=None)


class InterpretationJobCreate(SQLModel, table=False):
    name: str = Field(max_length=200)
    description: str = Field(default="", max_length=1000)
    project_id: int
    input_dataset_id: int
    model_id: int
    task_type: InterpretationTaskType
    output_format: OutputFormat
    processing_parameters: Dict[str, Any] = Field(default_factory=dict)
    processing_area_geojson: Optional[Dict[str, Any]] = Field(default=None)


class InterpretationJobUpdate(SQLModel, table=False):
    status: Optional[ProcessingStatus] = Field(default=None)
    progress_percentage: Optional[Decimal] = Field(default=None, decimal_places=2)
    current_step: Optional[str] = Field(default=None, max_length=200)
    error_message: Optional[str] = Field(default=None, max_length=1000)


class InterpretationModelCreate(SQLModel, table=False):
    name: str = Field(max_length=200)
    description: str = Field(default="", max_length=1000)
    version: str = Field(max_length=50)
    supported_tasks: List[str]
    supported_input_formats: List[str]
    supported_output_formats: List[str]
    model_path: str = Field(max_length=500)
    config_parameters: Dict[str, Any] = Field(default_factory=dict)
    hardware_requirements: Dict[str, Any] = Field(default_factory=dict)


class LandCoverClassCreate(SQLModel, table=False):
    name: str = Field(max_length=100)
    description: str = Field(default="", max_length=500)
    code: int
    color_hex: str = Field(max_length=7)
    parent_class_id: Optional[int] = Field(default=None)
    level: int = Field(default=1)


class AnalyticsDashboardCreate(SQLModel, table=False):
    name: str = Field(max_length=200)
    description: str = Field(default="", max_length=1000)
    project_id: int
    layout_config: Dict[str, Any] = Field(default_factory=dict)
    chart_configs: List[Dict[str, Any]] = Field(default_factory=list)
    data_sources: List[int] = Field(default_factory=list)
    refresh_interval_minutes: int = Field(default=60)
    is_public: bool = Field(default=False)


class AnalyticsDashboardUpdate(SQLModel, table=False):
    name: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    layout_config: Optional[Dict[str, Any]] = Field(default=None)
    chart_configs: Optional[List[Dict[str, Any]]] = Field(default=None)
    data_sources: Optional[List[int]] = Field(default=None)
    refresh_interval_minutes: Optional[int] = Field(default=None)
    is_public: Optional[bool] = Field(default=None)
