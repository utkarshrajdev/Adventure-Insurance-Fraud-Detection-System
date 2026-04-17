import React, { useState } from 'react'
import Navigation from '@components/Navigation'
import ClaimForm from '@components/ClaimForm'
import FraudAssessment from '@components/FraudAssessment'
import { fraudDetectionAPI } from '@services/api'
import type { ClaimRequest, FraudResponse } from '@types'

const SubmitClaimPage: React.FC = () => {
  const [loading, setLoading] = useState(false)
  const [assessment, setAssessment] = useState<FraudResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  const handleSubmitClaim = async (formData: ClaimRequest) => {
    setLoading(true)
    setError(null)
    
    try {
      const result = await fraudDetectionAPI.predictClaim(formData)
      setAssessment(result)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to process claim')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-neutral-50">
      <Navigation user={{ name: 'John Doe', email: 'john@example.com' }} />

      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Submit Insurance Claim</h1>
          <p className="text-gray-600 mt-2">Provide details about your incident and we'll analyze it in seconds</p>
        </div>

        {/* Error Alert */}
        {error && (
          <div className="mb-6 p-4 bg-danger-50 border border-danger-200 rounded-lg text-danger-700">
            {error}
          </div>
        )}

        {/* Assessment Result */}
        {assessment ? (
          <>
            <FraudAssessment assessment={assessment} />
            <div className="mt-8 text-center">
              <button
                onClick={() => setAssessment(null)}
                className="btn-secondary"
              >
                Submit Another Claim
              </button>
            </div>
          </>
        ) : (
          /* Claim Form */
          <div className="card">
            <ClaimForm onSubmit={handleSubmitClaim} loading={loading} />
          </div>
        )}
      </main>
    </div>
  )
}

export default SubmitClaimPage
