from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    status: str
    database_connected: bool
    postgis_version: str | None = None
    ollama_connected: bool = False
    ollama_model: str | None = None


class EmptyCollection(BaseModel):
    items: list[dict[str, Any]]
    message: str


class DashboardSummary(BaseModel):
    claims_received: int | None
    claims_approved: int | None
    claims_pending: int | None
    claims_rejected: int | None
    has_data: bool
    message: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterUserRequest(BaseModel):
    username: str = Field(min_length=3, max_length=60)
    email: str
    full_name: str
    password: str = Field(min_length=6)
    role: str = "readonly_user"
    designation: str | None = None
    department: str | None = None
    preferred_language: str = "en"
    assigned_state_id: int | None = None
    assigned_district_id: int | None = None
    assigned_block_id: int | None = None
    assigned_village_id: int | None = None


class UserBlockSummary(BaseModel):
    id: int
    name: str
    district_id: int
    district_name: str | None = None
    state_id: int | None = None
    state_name: str | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    full_name: str
    role: str
    portal_type: str = "viewer_applicant"
    designation: str | None = None
    department: str | None = None
    contact_number: str | None = None
    residential_address: str | None = None
    preferred_language: str
    assigned_state_id: int | None = None
    assigned_district_id: int | None = None
    assigned_block_id: int | None = None
    assigned_village_id: int | None = None
    assigned_blocks: list[UserBlockSummary] = Field(default_factory=list)
    is_active: bool


class ApplicantRegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=60)
    email: str
    full_name: str = Field(min_length=2)
    password: str = Field(min_length=6)
    contact_number: str | None = None
    residential_address: str | None = None
    preferred_language: str = "en"


class OfficerCreateRequest(BaseModel):
    username: str = Field(min_length=3, max_length=60)
    email: str
    full_name: str = Field(min_length=2)
    password: str = Field(min_length=6)
    role: str = "block_officer"
    designation: str | None = None
    department: str | None = None
    contact_number: str | None = None
    block_ids: list[int] = Field(default_factory=list)
    assigned_state_id: int | None = None
    assigned_district_id: int | None = None


class OfficerBlockAssignRequest(BaseModel):
    block_ids: list[int]


class UserStatusRequest(BaseModel):
    is_active: bool


class ApplicantClaimCreateRequest(BaseModel):
    claim_type: str = Field(pattern="^(IFR|CR|CFR)$")
    applicant_name: str = Field(min_length=2)
    father_or_mother_name: str | None = None
    spouse_name: str | None = None
    contact_number: str = Field(min_length=6)
    residential_address: str = Field(min_length=4)
    claimant_category: str = "FDST"
    tribe_or_community: str | None = None
    gram_sabha_name: str | None = None
    state_id: int
    district_id: int
    block_id: int
    village_id: int | None = None
    area_claimed: float = Field(gt=0)
    area_unit: str = Field(default="ha", pattern="^(ha|acres|sq_m)$")
    location_description: str | None = None
    claim_description: str = Field(min_length=5)
    survey_number: str | None = None
    compartment_number: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    occupied_before_cutoff: bool = True
    evidence_submitted: list[str] = Field(default_factory=list)
    document_ids: list[int] = Field(default_factory=list)


class ApplicantCorrectionRequest(BaseModel):
    remarks: str | None = None
    evidence_submitted: list[str] = Field(default_factory=list)
    document_ids: list[int] = Field(default_factory=list)
    claim_description: str | None = None
    survey_number: str | None = None


class FieldVerificationRequest(BaseModel):
    field_verification_notes: str = Field(min_length=3)
    officer_remarks: str | None = None
    to_status: str | None = None
    to_stage: str | None = None
    requested_documents: list[str] | None = None
    boundary_verified: bool | None = None


class ComplaintCreateRequest(BaseModel):
    applicant_name: str = Field(min_length=2)
    contact_number: str = Field(min_length=6)
    residential_address: str = Field(min_length=4)
    category: str = "delay_in_verification"
    description: str = Field(min_length=10)
    claim_number_ref: str | None = None
    state_id: int | None = None
    district_id: int | None = None
    block_id: int | None = None
    village_id: int | None = None
    priority: str = "Medium"
    supporting_document_ids: list[int] = Field(default_factory=list)


class ComplaintUpdateRequest(BaseModel):
    status: str | None = None
    priority: str | None = None
    officer_remarks: str | None = None
    resolution_notes: str | None = None
    assigned_officer_id: int | None = None


class ClaimCreateRequest(BaseModel):
    claim_number: str | None = None
    claim_type: str = Field(pattern="^(IFR|CR|CFR)$")
    applicant_name: str = Field(min_length=2)
    spouse_name: str | None = None
    father_or_mother_name: str | None = None
    household_id: str | None = None
    claimant_category: str | None = "FDST"
    tribe_or_community: str | None = None
    state_id: int
    district_id: int
    block_id: int | None = None
    gram_panchayat_id: int | None = None
    village_id: int | None = None
    application_date: date | None = None
    occupied_before_cutoff: bool | None = True
    otfd_three_generations_verified: bool | None = None
    land_area_claimed_ha: float | None = None
    area_habitation_ha: float | None = None
    area_cultivation_ha: float | None = None
    survey_number: str | None = None
    compartment_number: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    evidence_submitted: list[str] | None = None
    missing_documents: list[str] | None = None
    officer_remarks: str | None = None
    data_origin: str = "officer_entry"


class ClaimUpdateRequest(BaseModel):
    applicant_name: str | None = None
    spouse_name: str | None = None
    father_or_mother_name: str | None = None
    claimant_category: str | None = None
    tribe_or_community: str | None = None
    block_id: int | None = None
    gram_panchayat_id: int | None = None
    village_id: int | None = None
    occupied_before_cutoff: bool | None = None
    otfd_three_generations_verified: bool | None = None
    land_area_claimed_ha: float | None = None
    area_habitation_ha: float | None = None
    area_cultivation_ha: float | None = None
    survey_number: str | None = None
    compartment_number: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    boundary_verified: bool | None = None
    evidence_submitted: list[str] | None = None
    missing_documents: list[str] | None = None
    officer_remarks: str | None = None


class ClaimStageTransitionRequest(BaseModel):
    to_status: str
    to_stage: str | None = None
    remarks: str | None = None
    rejection_reason: str | None = None
    returned_reason: str | None = None


class PriorityOverrideRequest(BaseModel):
    override_score: float = Field(ge=0.0, le=100.0)
    reason: str = Field(min_length=5)


class CommunityCreateRequest(BaseModel):
    state_id: int
    district_id: int | None = None
    block_id: int | None = None
    village_id: int | None = None
    name: str = Field(min_length=2)
    community_type: str = "ST"
    clan_name: str | None = None
    households_count: int | None = None
    population: int | None = None
    primary_livelihood: str | None = None
    forest_dependence_notes: str | None = None
    cfr_area_ha: float | None = None
    is_pvtg: bool = False


class VillageCreateRequest(BaseModel):
    block_id: int
    gram_panchayat_id: int | None = None
    name: str
    lgd_code: str | None = None
    population: int | None = None
    st_population: int | None = None
    households: int | None = None
    centroid_lat: float | None = None
    centroid_lon: float | None = None
    forest_area_ha: float | None = None
    agricultural_land_ha: float | None = None
    built_up_area_ha: float | None = None
    water_body_area_ha: float | None = None
    other_area_ha: float | None = None
    is_forest_village: bool | None = None
    is_fra_potential: bool | None = True


class DocumentVerifyRequest(BaseModel):
    verified_fields: dict[str, Any]
    translated_text: str | None = None
    claim_id: int | None = None


class MeasureRequest(BaseModel):
    mode: str = Field(pattern="^(distance|area)$")
    coordinates: list[list[float]]


class AiInsightRequest(BaseModel):
    state_id: int | None = None
    district_id: int | None = None
    village_id: int | None = None
    claim_id: int | None = None
    question: str | None = None


class TranslateRequest(BaseModel):
    text: str
    source_lang: str = "auto"
    target_lang: str = "en"


class TaskCreateRequest(BaseModel):
    title: str = Field(min_length=3)
    description: str | None = None
    task_type: str = "claim_verification"
    claim_id: int | None = None
    document_id: int | None = None
    assigned_to_user_id: int | None = None
    due_date: date | None = None
    priority: str = "Medium"


class TaskUpdateRequest(BaseModel):
    status: str | None = None
    priority: str | None = None
    remarks: str | None = None
    due_date: date | None = None


class FraRuleCreateRequest(BaseModel):
    rule_code: str
    section_reference: str
    claim_type: str = "ALL"
    title: str
    description: str
    is_legal_requirement: bool = True
    criteria_json: dict[str, Any] = Field(default_factory=dict)
