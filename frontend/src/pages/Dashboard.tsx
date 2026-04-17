import React, { useEffect, useState } from 'react'
import Navigation from '@components/Navigation'
import { TrendingUp, Clock, CheckCircle2, AlertCircle } from 'lucide-react'
import { fraudDetectionAPI } from '@services/api'
import type { HealthResponse } from '@types'

const Dashboard: React.FC = () => {
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const checkHealth = async () => {
      try {
        const data = await fraudDetectionAPI.checkHealth()
        setHealth(data)
      } catch (error) {
        console.error('Failed to check API health:', error)
      } finally {
        setLoading(false)
      }
    }

    checkHealth()
  }, [])

  const mockClaims = [
    { id: 'CLAIM_001', status: 'approved', amount: 15000, type: 'Rock Climbing', date: '2026-02-18' },
    { id: 'CLAIM_002', status: 'processing', amount: 45000, type: 'Paragliding', date: '2026-02-19' },
    { id: 'CLAIM_003', status: 'needs_review', amount: 8500, type: 'Skiing', date: '2026-02-20' },
  ]

  return (
    <div className="min-h-screen bg-neutral-50">
      <Navigation user={{ name: 'John Doe', email: 'john@example.com' }} />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Welcome Back, John</h1>
          <p className="text-gray-600">Here's an overview of your insurance claims and account status</p>
        </div>

        {/* Quick Stats */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          <div className="card">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">Total Claims</p>
                <p className="text-3xl font-bold mt-2">12</p>
              </div>
              <TrendingUp size={32} className="text-primary-500" />
            </div>
          </div>

          <div className="card">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">Approved</p>
                <p className="text-3xl font-bold mt-2">10</p>
              </div>
              <CheckCircle2 size={32} className="text-success-500" />
            </div>
          </div>

          <div className="card">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">Pending Review</p>
                <p className="text-3xl font-bold mt-2">1</p>
              </div>
              <Clock size={32} className="text-warning-500" />
            </div>
          </div>

          <div className="card">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600">API Status</p>
                <p className={`text-sm font-semibold mt-2 ${health?.status === 'healthy' ? 'text-success-600' : 'text-danger-600'}`}>
                  {loading ? 'Checking...' : health?.status === 'healthy' ? '✅ Healthy' : '❌ Offline'}
                </p>
              </div>
              <AlertCircle size={32} className={health?.status === 'healthy' ? 'text-success-500' : 'text-danger-500'} />
            </div>
          </div>
        </div>

        {/* Recent Claims */}
        <div className="card mb-8">
          <h2 className="text-xl font-bold mb-4">Recent Claims</h2>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-neutral-200">
                  <th className="text-left py-3 px-4 font-semibold text-gray-900">Claim ID</th>
                  <th className="text-left py-3 px-4 font-semibold text-gray-900">Type</th>
                  <th className="text-left py-3 px-4 font-semibold text-gray-900">Date</th>
                  <th className="text-left py-3 px-4 font-semibold text-gray-900">Amount</th>
                  <th className="text-left py-3 px-4 font-semibold text-gray-900">Status</th>
                </tr>
              </thead>
              <tbody>
                {mockClaims.map((claim) => (
                  <tr key={claim.id} className="border-b border-neutral-100 hover:bg-neutral-50">
                    <td className="py-4 px-4 font-mono text-sm">{claim.id}</td>
                    <td className="py-4 px-4">{claim.type}</td>
                    <td className="py-4 px-4 text-sm">{claim.date}</td>
                    <td className="py-4 px-4 font-semibold">${claim.amount.toLocaleString()}</td>
                    <td className="py-4 px-4">
                      <span
                        className={`px-3 py-1 rounded-full text-sm font-medium ${
                          claim.status === 'approved'
                            ? 'bg-success-50 text-success-600'
                            : claim.status === 'processing'
                              ? 'bg-warning-50 text-warning-600'
                              : 'bg-primary-50 text-primary-600'
                        }`}
                      >
                        {claim.status.charAt(0).toUpperCase() + claim.status.slice(1)}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* CTA */}
        <div className="bg-gradient-to-r from-primary-500 to-primary-600 rounded-xl p-8 text-white">
          <h2 className="text-2xl font-bold mb-2">Ready to File a New Claim?</h2>
          <p className="mb-4 text-primary-100">Our intelligent system will analyze your claim in seconds</p>
          <a href="/submit-claim" className="inline-block btn-primary bg-white text-primary-600 hover:bg-gray-100">
            Submit New Claim
          </a>
        </div>
      </main>
    </div>
  )
}

export default Dashboard
