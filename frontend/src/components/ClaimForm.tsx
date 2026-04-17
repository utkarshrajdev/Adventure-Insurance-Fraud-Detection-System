import React from 'react'
import { useForm } from 'react-hook-form'
import type { ClaimRequest } from '@types'

interface ClaimFormProps {
  onSubmit: (data: ClaimRequest) => void
  loading?: boolean
}

const ClaimForm: React.FC<ClaimFormProps> = ({ onSubmit, loading = false }) => {
  const { register, handleSubmit, formState: { errors } } = useForm<ClaimRequest>({
    defaultValues: {
      claim_id: `CLAIM_${Date.now()}`,
      tabular_features: {
        policy_age_days: 365,
        premium_monthly: 250,
        coverage_amount: 200000,
        previous_claims_count: 0,
        previous_claims_paid: 0,
        claim_amount_requested: 15000,
        days_since_policy_start: 500,
        claimant_age: 32,
        experience_years: 5,
        certification_level: 2,
        num_dependents: 1,
        incident_day_of_week: 3,
        incident_hour: 14,
        reported_delay_days: 1,
        location_remoteness: 0.5,
        num_witnesses: 2,
        hospital_visit: 1,
        police_report_filed: 0,
        equipment_age_years: 1,
        equipment_purchase_proof: 1,
        claimed_equipment_value: 2500,
        gps_data_available: 1,
        gps_anomaly_score: 0.1,
        track_duration_minutes: 90,
        weather_severity: 0.3,
        season: 2,
        ip_country_mismatch: 0,
        claim_submission_hour: 10,
        multiple_policies: 0,
        referred_by_agent: 1,
        social_media_check_flag: 0,
        img_image_count: 3,
        img_has_exif: 1,
        img_exif_gps_matches_claim: 1,
        img_image_hash_unique: 1,
        img_reverse_image_search_flag: 0,
        img_injury_visible: 1,
        img_equipment_damage_visible: 1,
      },
    },
  })

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
      {/* Claim Narrative */}
      <div>
        <label className="block text-sm font-medium text-gray-900 mb-2">
          Describe What Happened
        </label>
        <textarea
          {...register('narrative')}
          rows={4}
          placeholder="Please provide a detailed description of the incident..."
          className="input-field"
        />
        {errors.narrative && <p className="text-danger-500 text-sm mt-1">{errors.narrative.message}</p>}
      </div>

      {/* Claim Details Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-900 mb-2">Claim Amount ($)</label>
          <input
            type="number"
            {...register('tabular_features.claim_amount_requested', { valueAsNumber: true })}
            className="input-field"
            placeholder="Enter amount"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-900 mb-2">Incident Date</label>
          <input type="date" className="input-field" />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-900 mb-2">Number of Witnesses</label>
          <input
            type="number"
            {...register('tabular_features.num_witnesses', { valueAsNumber: true })}
            className="input-field"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-900 mb-2">Hospital Visit Required?</label>
          <select {...register('tabular_features.hospital_visit', { valueAsNumber: true })} className="input-field">
            <option value={0}>No</option>
            <option value={1}>Yes</option>
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-900 mb-2">Police Report Filed?</label>
          <select {...register('tabular_features.police_report_filed', { valueAsNumber: true })} className="input-field">
            <option value={0}>No</option>
            <option value={1}>Yes</option>
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-900 mb-2">Equipment Age (years)</label>
          <input
            type="number"
            step="0.1"
            {...register('tabular_features.equipment_age_years', { valueAsNumber: true })}
            className="input-field"
          />
        </div>
      </div>

      {/* Document Upload */}
      <div>
        <label className="block text-sm font-medium text-gray-900 mb-2">Supporting Documents</label>
        <div className="border-2 border-dashed border-neutral-300 rounded-lg p-8 text-center hover:border-primary-400 transition">
          <p className="text-gray-600">Drag and drop files here, or click to select</p>
          <p className="text-sm text-gray-500">PDF, JPG, PNG up to 10MB each</p>
        </div>
      </div>

      {/* Submit Button */}
      <button
        type="submit"
        disabled={loading}
        className="w-full btn-primary"
      >
        {loading ? 'Processing...' : 'Submit Claim'}
      </button>
    </form>
  )
}

export default ClaimForm
