import React, { useRef, useState } from 'react'
import { useForm } from 'react-hook-form'
import type { ClaimRequest } from '@types'

interface ClaimFormProps {
  onSubmit: (data: ClaimRequest) => void
  loading?: boolean
}

const ClaimForm: React.FC<ClaimFormProps> = ({ onSubmit, loading = false }) => {
  const fileInputRef = useRef<HTMLInputElement | null>(null)
  const [uploadedFiles, setUploadedFiles] = useState<File[]>([])
  const { register, handleSubmit, setValue, formState: { errors } } = useForm<ClaimRequest>({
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

  const handleOpenFilePicker = () => {
    fileInputRef.current?.click()
  }

  const handleFileSelection = (files: FileList | null) => {
    if (!files) return
    setUploadedFiles(Array.from(files))
  }

  const handleDropFiles: React.DragEventHandler<HTMLDivElement> = (event) => {
    event.preventDefault()
    handleFileSelection(event.dataTransfer.files)
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
      {/* Identity and policy details */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-900 mb-2">Claim ID</label>
          <input
            type="text"
            {...register('claim_id')}
            className="input-field"
            placeholder="CLAIM_12345"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-900 mb-2">Claimant Age</label>
          <input
            type="number"
            {...register('tabular_features.claimant_age', { valueAsNumber: true })}
            className="input-field"
            min={18}
          />
        </div>
      </div>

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
          <label className="block text-sm font-medium text-gray-900 mb-2">Policy Age (days)</label>
          <input
            type="number"
            {...register('tabular_features.policy_age_days', { valueAsNumber: true })}
            className="input-field"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-900 mb-2">Coverage Amount ($)</label>
          <input
            type="number"
            {...register('tabular_features.coverage_amount', { valueAsNumber: true })}
            className="input-field"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-900 mb-2">Monthly Premium ($)</label>
          <input
            type="number"
            step="0.01"
            {...register('tabular_features.premium_monthly', { valueAsNumber: true })}
            className="input-field"
          />
        </div>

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
          <input
            type="date"
            className="input-field"
            onChange={(event) => {
              const selected = event.target.value
              if (!selected) return

              const incidentDate = new Date(selected)
              const now = new Date()

              const dayOfWeek = incidentDate.getDay()
              const hour = incidentDate.getHours()
              const delayDays = Math.max(
                0,
                Math.floor((now.getTime() - incidentDate.getTime()) / (1000 * 60 * 60 * 24))
              )
              const season = Math.floor((incidentDate.getMonth() + 3) / 3)

              setValue('tabular_features.incident_day_of_week', dayOfWeek)
              setValue('tabular_features.incident_hour', hour)
              setValue('tabular_features.reported_delay_days', delayDays)
              setValue('tabular_features.season', season)
            }}
          />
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

        <div>
          <label className="block text-sm font-medium text-gray-900 mb-2">Reported Delay (days)</label>
          <input
            type="number"
            {...register('tabular_features.reported_delay_days', { valueAsNumber: true })}
            className="input-field"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-900 mb-2">GPS Data Available?</label>
          <select {...register('tabular_features.gps_data_available', { valueAsNumber: true })} className="input-field">
            <option value={0}>No</option>
            <option value={1}>Yes</option>
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-900 mb-2">GPS Anomaly Score (0-1)</label>
          <input
            type="number"
            step="0.01"
            min={0}
            max={1}
            {...register('tabular_features.gps_anomaly_score', { valueAsNumber: true })}
            className="input-field"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-900 mb-2">Image Count</label>
          <input
            type="number"
            {...register('tabular_features.img_image_count', { valueAsNumber: true })}
            className="input-field"
            min={0}
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-900 mb-2">Image EXIF Available?</label>
          <select {...register('tabular_features.img_has_exif', { valueAsNumber: true })} className="input-field">
            <option value={0}>No</option>
            <option value={1}>Yes</option>
          </select>
        </div>
      </div>

      {/* Document Upload */}
      <div>
        <label className="block text-sm font-medium text-gray-900 mb-2">Supporting Documents</label>
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.png,.jpg,.jpeg"
          multiple
          className="hidden"
          onChange={(event) => handleFileSelection(event.target.files)}
        />
        <div
          className="border-2 border-dashed border-neutral-300 rounded-lg p-8 text-center hover:border-primary-400 transition cursor-pointer"
          onClick={handleOpenFilePicker}
          onDragOver={(event) => event.preventDefault()}
          onDrop={handleDropFiles}
          role="button"
          tabIndex={0}
          onKeyDown={(event) => {
            if (event.key === 'Enter' || event.key === ' ') {
              event.preventDefault()
              handleOpenFilePicker()
            }
          }}
        >
          <p className="text-gray-600">Drag and drop files here, or click to select</p>
          <p className="text-sm text-gray-500">PDF, JPG, PNG up to 10MB each</p>
          {uploadedFiles.length > 0 && (
            <p className="text-sm text-primary-700 mt-2">
              {uploadedFiles.length} file(s) selected: {uploadedFiles.map((file) => file.name).join(', ')}
            </p>
          )}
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
