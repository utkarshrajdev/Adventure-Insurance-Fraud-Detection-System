import axios from 'axios'
import type { ClaimRequest, FraudResponse, HealthResponse } from '@types'

// Use Vite environment variables when available (VITE_API_URL). Fall back to
// legacy REACT_APP_API_URL or localhost for compatibility.
const env: any = (import.meta as any).env || {}
const API_BASE_URL = env.VITE_API_URL || env.REACT_APP_API_URL || 'http://127.0.0.1:8000'

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Add error interceptor
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error)
    return Promise.reject(error)
  }
)

export const fraudDetectionAPI = {
  // Health check
  async checkHealth(): Promise<HealthResponse> {
    const response = await apiClient.get('/health')
    return response.data
  },

  // Single claim prediction
  async predictClaim(claim: ClaimRequest): Promise<FraudResponse> {
    const response = await apiClient.post('/predict', claim)
    return response.data
  },

  // Batch predictions
  async predictBatch(claims: ClaimRequest[]): Promise<FraudResponse[]> {
    const response = await apiClient.post('/predict/batch', { claims })
    return response.data
  },

  // Get metrics
  async getMetrics(): Promise<any> {
    const response = await apiClient.get('/metrics')
    return response.data
  },
}

export default apiClient
