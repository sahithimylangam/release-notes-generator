from enum import Enum
from typing import Literal, Optional
from pydantic import BaseModel, Field


class ArtifactType(str, Enum):
    jira   = "jira"
    commit = "commit"
    pr     = "pr"
    other  = "other"


class ChangeCategory(str, Enum):
    bug_fix        = "bug_fix"
    enhancement    = "enhancement"
    breaking_change= "breaking_change"
    new_feature    = "new_feature"
    deprecation    = "deprecation"
    security       = "security"
    performance    = "performance"
    documentation  = "documentation"


RiskLevel = Literal["low", "medium", "high"]


class Artifact(BaseModel):
    type:    ArtifactType
    content: str


class ActionItem(BaseModel):
    owner:       str   # e.g. "DevOps", "Support", "All customers"
    action:      str   # what must be done
    urgency:     RiskLevel


class ClassifiedChange(BaseModel):
    summary:          str
    category:         ChangeCategory
    confidence:       float = Field(ge=0.0, le=1.0)
    risk_level:       RiskLevel
    technical_detail: str
    affected_areas:   list[str] = Field(default_factory=list)   # e.g. ["auth", "API"]
    action_items:     list[ActionItem] = Field(default_factory=list)


class GenerateRequest(BaseModel):
    artifacts:    list[Artifact]
    version:      str = "1.0.0"
    release_date: str = ""


class GenerateResponse(BaseModel):
    version:          str
    release_date:     str
    classifications:  list[ClassifiedChange]
    highlights:       list[str]          # top 3 most impactful
    customer_notes:   str                # markdown
    internal_notes:   str                # markdown
    html_notes:       Optional[str] = None  # HTML customer notes (stretch)
    overall_risk:     RiskLevel
    summary_line:     str = ""           # one-sentence executive summary
    breaking_count:   int = 0
    has_action_items: bool = False
