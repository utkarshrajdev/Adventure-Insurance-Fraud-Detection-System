export interface TabularFeatures {
  policy_age_days: number;
  premium_monthly: number;
  coverage_amount: number;
  previous_claims_count: number;
  previous_claims_paid: number;
  claim_amount_requested: number;
  days_since_policy_start: number;
  claimant_age: number;
  experience_years: number;
  certification_level: number;
  num_dependents: number;
  incident_day_of_week: number;
  incident_hour: number;
  reported_delay_days: number;
  location_remoteness: number;
  num_witnesses: number;
  hospital_visit: number;
  police_report_filed: number;
  equipment_age_years: number;
  equipment_purchase_proof: number;
  claimed_equipment_value: number;
  gps_data_available: number;
  gps_anomaly_score: number;
  track_duration_minutes: number;
  weather_severity: number;
  season: number;
  ip_country_mismatch: number;
  claim_submission_hour: number;
  multiple_policies: number;
  referred_by_agent: number;
  social_media_check_flag: number;
  img_image_count: number;
  img_has_exif: number;
  img_exif_gps_matches_claim: number;
  img_image_hash_unique: number;
  img_reverse_image_search_flag: number;
  img_injury_visible: number;
  img_equipment_damage_visible: number;
}

export interface ClaimRequest {
  claim_id: string;
  narrative?: string;
  tabular_features?: TabularFeatures;
  gps_track?: Array<[number, number, number, number, number, number]>;
  igc_content?: string;
}

export interface FraudResponse {
  claim_id: string;
  fraud_probability: number;
  is_fraud: boolean;
  risk_tier: string;
  confidence: number;
  latency_ms: number;
  recommended_action: string;
  per_modality: {
    visual: number;
    text: number;
    telemetry: number;
    tabular: number;
  };
  igc_tamper_prob: number;
  igc_flags: string[];
  top_fraud_signals: Array<{
    signal: string;
    severity: string;
  }>;
  adjuster_notes: string;
}

export interface HealthResponse {
  status: string;
  models_loaded: boolean;
  device: string;
  version: string;
}

export interface Claim {
  id: string;
  created_at: string;
  claimant_name: string;
  incident_type: string;
  amount_requested: number;
  status: 'submitted' | 'processing' | 'approved' | 'rejected' | 'needs_review';
  fraud_assessment?: FraudResponse;
}

export interface User {
  id: string;
  name: string;
  email: string;
  policy_number: string;
  member_since: string;
}
