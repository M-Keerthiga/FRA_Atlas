export interface HealthStatus {
  status: string;
  database_connected: boolean;
  postgis_version: string | null;
  ollama_connected: boolean;
  ollama_model: string | null;
}

export interface AssignedBlockItem {
  id: number;
  name: string;
  district_id: number;
  district_name?: string | null;
  state_id?: number | null;
  state_name?: string | null;
  centroid_lat?: number | null;
  centroid_lon?: number | null;
}

export interface AuthUser {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: string;
  portal_type?: "super_admin" | "block_officer" | "viewer_applicant";
  designation?: string | null;
  department?: string | null;
  contact_number?: string | null;
  residential_address?: string | null;
  preferred_language: string;
  assigned_state_id?: number | null;
  assigned_district_id?: number | null;
  assigned_block_id?: number | null;
  assigned_village_id?: number | null;
  assigned_blocks?: AssignedBlockItem[];
  is_active: boolean;
}

export interface StateItem {
  id: number;
  code: string | null;
  name: string;
  lgd_code?: string | null;
  centroid_lat?: number | null;
  centroid_lon?: number | null;
}

export interface DistrictItem {
  id: number;
  state_id: number;
  code?: string | null;
  name: string;
  centroid_lat?: number | null;
  centroid_lon?: number | null;
  forest_area_ha?: number | null;
  agricultural_land_ha?: number | null;
  is_lwe: boolean;
  fra_potential_villages?: number | null;
  potential_ifr_sqkm?: number | null;
  potential_cfr_sqkm?: number | null;
}

export interface BlockItem {
  id: number;
  district_id: number;
  name: string;
  centroid_lat?: number | null;
  centroid_lon?: number | null;
}

export interface VillageItem {
  id: number;
  block_id: number;
  gram_panchayat_id?: number | null;
  name: string;
  lgd_code?: string | null;
  population?: number | null;
  st_population?: number | null;
  households?: number | null;
  centroid_lat?: number | null;
  centroid_lon?: number | null;
  forest_area_ha?: number | null;
  agricultural_land_ha?: number | null;
  built_up_area_ha?: number | null;
  water_body_area_ha?: number | null;
  other_area_ha?: number | null;
  is_forest_village?: boolean | null;
  is_fra_potential?: boolean | null;
}

export interface ClaimItem {
  id: number;
  claim_number: string;
  claim_type: "IFR" | "CR" | "CFR";
  applicant_name: string;
  spouse_name?: string | null;
  father_or_mother_name?: string | null;
  household_id?: string | null;
  claimant_category?: string | null;
  tribe_or_community?: string | null;
  state_id: number;
  district_id: number;
  block_id?: number | null;
  gram_panchayat_id?: number | null;
  village_id?: number | null;
  application_date?: string | null;
  occupied_before_cutoff?: boolean | null;
  otfd_three_generations_verified?: boolean | null;
  claim_status: string;
  processing_stage: string;
  land_area_claimed_ha?: number | null;
  area_unit?: string;
  area_habitation_ha?: number | null;
  area_cultivation_ha?: number | null;
  survey_number?: string | null;
  compartment_number?: string | null;
  claim_description?: string | null;
  location_description?: string | null;
  contact_number?: string | null;
  residential_address?: string | null;
  gram_sabha_name?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  boundary_verified?: boolean;
  verification_status?: string;
  gram_sabha_recommendation?: string | null;
  sdlc_recommendation?: string | null;
  dlc_decision?: string | null;
  approval_date?: string | null;
  rejection_reason?: string | null;
  returned_reason?: string | null;
  missing_documents?: string[];
  requested_documents?: string[];
  evidence_submitted?: string[];
  field_verification_notes?: string | null;
  field_verified_at?: string | null;
  state_name?: string | null;
  district_name?: string | null;
  block_name?: string | null;
  village_name?: string | null;
  priority_score?: number | null;
  priority_category?: string | null;
  priority_factors?: Array<{ factor: string; points: number; reason: string }> | null;
  priority_override_score?: number | null;
  priority_override_reason?: string | null;
  officer_remarks?: string | null;
  data_origin?: string;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface ComplaintItem {
  id: number;
  complaint_number: string;
  user_id: number;
  claim_id?: number | null;
  claim_number_ref?: string | null;
  applicant_name: string;
  contact_number?: string | null;
  residential_address?: string | null;
  state_id?: number | null;
  state_name?: string | null;
  district_id?: number | null;
  district_name?: string | null;
  block_id?: number | null;
  block_name?: string | null;
  village_id?: number | null;
  village_name?: string | null;
  category: string;
  description: string;
  status: string;
  priority: string;
  assigned_officer_id?: number | null;
  assigned_officer_name?: string | null;
  officer_remarks?: string | null;
  resolution_notes?: string | null;
  supporting_document_ids?: number[];
  submission_date?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  history?: Array<{
    id: number;
    from_status?: string | null;
    to_status: string;
    remarks?: string | null;
    changed_at?: string | null;
  }>;
}

export interface MprStateRow {
  id: number;
  state_id?: number | null;
  serial_no?: number | null;
  state_name: string;
  reporting_period: string;
  annexure_ref: string;
  ifr_claims_received?: number | null;
  cr_claims_received?: number | null;
  total_claims_received?: number | null;
  ifr_titles_distributed?: number | null;
  cr_titles_distributed?: number | null;
  total_titles_distributed?: number | null;
  total_rejected?: number | null;
  total_disposed?: number | null;
  total_land_ha?: number | null;
  pct_disposed?: number | null;
  pct_titles_distributed?: number | null;
  nodal_officer_appointed?: string | null;
  sdlc_formed?: string | null;
  dlc_formed?: string | null;
  slmc_formed?: string | null;
  is_lwe_state: boolean;
  is_total_row: boolean;
  remarks?: string | null;
}

export interface DashboardSummary {
  mpr_summary: {
    scope: string;
    reporting_period: string;
    ifr_claims_received?: number | null;
    cr_claims_received?: number | null;
    total_claims_received?: number | null;
    ifr_titles_distributed?: number | null;
    cr_titles_distributed?: number | null;
    total_titles_distributed?: number | null;
    total_rejected?: number | null;
    total_land_ha?: number | null;
    pct_disposed?: number | null;
    pct_titles_distributed?: number | null;
    is_lwe_state: boolean;
    remarks?: string | null;
  } | null;
  district_fact_sheet: {
    district_id: number;
    name: string;
    blocks_count?: number | null;
    gps_count?: number | null;
    total_villages?: number | null;
    inhabited_villages?: number | null;
    fra_potential_villages?: number | null;
    total_forest_area_sqkm?: number | null;
    potential_fra_area_sqkm?: number | null;
    potential_ifr_sqkm?: number | null;
    potential_cfr_sqkm?: number | null;
    is_lwe: boolean;
  } | null;
  village_profile: {
    village_id: number;
    name: string;
    lgd_code?: string | null;
    population?: number | null;
    st_population?: number | null;
    households?: number | null;
    forest_area_ha?: number | null;
    agricultural_land_ha?: number | null;
    built_up_area_ha?: number | null;
    water_body_area_ha?: number | null;
    other_area_ha?: number | null;
    is_forest_village?: boolean | null;
    is_fra_potential?: boolean | null;
  } | null;
  live_claims: {
    total: number;
    approved: number;
    pending: number;
    rejected: number;
    high_priority: number;
  };
  registry_counts: {
    states: number;
    districts: number;
    villages: number;
    communities: number;
    documents: number;
    schemes: number;
    tasks_open: number;
    rules: number;
  };
}
