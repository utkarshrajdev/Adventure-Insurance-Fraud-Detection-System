import React from 'react'
import { AlertCircle, CheckCircle2, XCircle, TrendingDown } from 'lucide-react'
import type { FraudResponse } from '@types'

interface FraudAssessmentProps {
  assessment: FraudResponse
}

const FraudAssessment: React.FC<FraudAssessmentProps> = ({ assessment }) => {
  const fraudProbability = Math.round(assessment.fraud_probability * 100)
  const isFraud = assessment.is_fraud

  const getRiskColor = (tier: string) => {
    switch (tier.toLowerCase()) {
      case 'low':
        return 'text-green-600 bg-green-50 border-green-200'
      case 'medium':
        return 'text-yellow-600 bg-yellow-50 border-yellow-200'
      case 'high':
        return 'text-orange-600 bg-orange-50 border-orange-200'
      case 'critical':
        return 'text-red-600 bg-red-50 border-red-200'
      default:
        return 'text-gray-600 bg-gray-50 border-gray-200'
    }
  }

  const getIcon = () => {
    if (isFraud) return <XCircle className="text-red-500" size={48} />
    return <CheckCircle2 className="text-green-500" size={48} />
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-start gap-4">
        {getIcon()}
        <div className="flex-1">
          <h2 className="text-2xl font-bold mb-2">
            {isFraud ? '⚠️ Potential Fraud Detected' : '✅ Claim Looks Legitimate'}
          </h2>
          <p className="text-gray-600">
            {isFraud
              ? 'Our system has identified potential fraud indicators in this claim.'
              : 'Based on our comprehensive analysis, this claim appears to be legitimate.'}
          </p>
        </div>
      </div>

      {/* Main Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="card">
          <div className="text-sm font-medium text-gray-600">Fraud Probability</div>
          <div className="mt-2 text-3xl font-bold text-gray-900">{fraudProbability}%</div>
          <div className="mt-2">
            <div className="w-full bg-gray-200 rounded-full h-2">
              <div
                className={`h-2 rounded-full transition-all ${
                  fraudProbability > 70 ? 'bg-red-500' : fraudProbability > 40 ? 'bg-yellow-500' : 'bg-green-500'
                }`}
                style={{ width: `${fraudProbability}%` }}
              />
            </div>
          </div>
        </div>

        <div className="card">
          <div className="text-sm font-medium text-gray-600">Risk Tier</div>
          <div className={`mt-2 px-3 py-1 rounded-lg border font-bold inline-block ${getRiskColor(assessment.risk_tier)}`}>
            {assessment.risk_tier.toUpperCase()}
          </div>
        </div>

        <div className="card">
          <div className="text-sm font-medium text-gray-600">Confidence</div>
          <div className="mt-2 text-3xl font-bold text-gray-900">{Math.round(assessment.confidence * 100)}%</div>
          <div className="text-xs text-gray-500 mt-2">Analysis certainty</div>
        </div>

        <div className="card">
          <div className="text-sm font-medium text-gray-600">Processing Time</div>
          <div className="mt-2 text-3xl font-bold text-gray-900">{assessment.latency_ms.toFixed(0)}</div>
          <div className="text-xs text-gray-500 mt-2">milliseconds</div>
        </div>
      </div>

      {/* Per-Modality Breakdown */}
      <div className="card">
        <h3 className="font-semibold text-lg mb-4">Analysis by Category</h3>
        <div className="space-y-3">
          {Object.entries(assessment.per_modality).map(([key, value]) => (
            <div key={key}>
              <div className="flex justify-between mb-2">
                <span className="text-sm font-medium capitalize text-gray-700">{key}</span>
                <span className="text-sm font-semibold text-gray-900">{Math.round(value * 100)}%</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div
                  className="h-2 rounded-full bg-primary-500 transition-all"
                  style={{ width: `${value * 100}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Recommended Action */}
      <div className={`card border-l-4 ${isFraud ? 'border-l-red-500 bg-red-50' : 'border-l-green-500 bg-green-50'}`}>
        <div className="flex gap-3">
          <AlertCircle size={20} className={isFraud ? 'text-red-600' : 'text-green-600'} />
          <div>
            <h4 className="font-semibold mb-1">Recommended Action</h4>
            <p className={isFraud ? 'text-red-700' : 'text-green-700'}>{assessment.recommended_action}</p>
          </div>
        </div>
      </div>

      {/* Fraud Signals */}
      {assessment.top_fraud_signals && assessment.top_fraud_signals.length > 0 && (
        <div className="card">
          <h3 className="font-semibold text-lg mb-4 flex items-center gap-2">
            <TrendingDown size={20} />
            Key Fraud Indicators
          </h3>
          <div className="space-y-2">
            {assessment.top_fraud_signals.slice(0, 5).map((signal, idx) => (
              <div key={idx} className="flex items-start gap-3 p-3 bg-gray-50 rounded-lg">
                <div className={`mt-1 w-2 h-2 rounded-full ${signal.severity === 'high' ? 'bg-red-500' : 'bg-yellow-500'}`} />
                <div>
                  <p className="font-medium text-gray-900">{signal.signal}</p>
                  <p className="text-sm text-gray-600 capitalize">Severity: {signal.severity}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Adjuster Notes */}
      {assessment.adjuster_notes && (
        <div className="card bg-blue-50 border-blue-200">
          <h3 className="font-semibold mb-2">Notes for Adjuster</h3>
          <p className="text-gray-700">{assessment.adjuster_notes}</p>
        </div>
      )}
    </div>
  )
}

export default FraudAssessment
