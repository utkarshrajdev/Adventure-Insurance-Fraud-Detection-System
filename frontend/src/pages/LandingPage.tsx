import React from 'react'
import { ArrowRight, Shield, Clock, Zap, BarChart3, CheckCircle2, Lock } from 'lucide-react'

const LandingPage: React.FC = () => {
  return (
    <div className="min-h-screen bg-white">
      {/* Navigation */}
      <nav className="flex justify-between items-center px-6 py-4 max-w-7xl mx-auto">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 bg-primary-500 rounded-lg flex items-center justify-center">
            <span className="text-white font-bold">IC</span>
          </div>
          <h1 className="text-xl font-bold text-gray-900">InsureCheck</h1>
        </div>
        <a href="/dashboard" className="btn-primary">
          Get Started
        </a>
      </nav>

      {/* Hero Section */}
      <section className="max-w-7xl mx-auto px-6 py-20">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-12 items-center">
          <div>
            <h1 className="text-5xl font-bold text-gray-900 mb-6 leading-tight">
              Insurance Claims Made <span className="text-primary-500">Simple & Smart</span>
            </h1>
            <p className="text-xl text-gray-600 mb-8">
              Get your insurance claims assessed in seconds with our AI-powered fraud detection system. No complicated forms. No waiting.
            </p>
            <div className="flex gap-4">
              <a href="/submit-claim" className="btn-primary">
                Submit a Claim <ArrowRight size={18} />
              </a>
              <a href="/dashboard" className="btn-secondary">
                View Dashboard
              </a>
            </div>
          </div>

          <div className="bg-gradient-to-br from-primary-100 to-primary-50 rounded-2xl p-12 flex items-center justify-center">
            <div className="text-center">
              <div className="text-6xl mb-4">⚡</div>
              <p className="text-gray-600 font-medium">Fast AI Analysis</p>
              <p className="text-3xl font-bold text-primary-600 mt-2">&lt;100ms</p>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="bg-neutral-50 py-20">
        <div className="max-w-7xl mx-auto px-6">
          <h2 className="text-4xl font-bold text-gray-900 mb-12 text-center">Why Choose InsureCheck?</h2>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {/* Feature 1 */}
            <div className="card">
              <div className="w-12 h-12 bg-primary-100 rounded-lg flex items-center justify-center mb-4">
                <Zap size={24} className="text-primary-600" />
              </div>
              <h3 className="text-xl font-bold mb-2">Lightning Fast</h3>
              <p className="text-gray-600">
                Get instant fraud assessment powered by advanced AI. Your claim processed in under 100 milliseconds.
              </p>
            </div>

            {/* Feature 2 */}
            <div className="card">
              <div className="w-12 h-12 bg-success-100 rounded-lg flex items-center justify-center mb-4">
                <Shield size={24} className="text-success-600" />
              </div>
              <h3 className="text-xl font-bold mb-2">Secure & Private</h3>
              <p className="text-gray-600">
                Your data is encrypted and processed with bank-level security. We never store sensitive information.
              </p>
            </div>

            {/* Feature 3 */}
            <div className="card">
              <div className="w-12 h-12 bg-warning-100 rounded-lg flex items-center justify-center mb-4">
                <BarChart3 size={24} className="text-warning-600" />
              </div>
              <h3 className="text-xl font-bold mb-2">AI-Powered Analysis</h3>
              <p className="text-gray-600">
                Our multimodal deep learning model analyzes every aspect of your claim for comprehensive fraud detection.
              </p>
            </div>

            {/* Feature 4 */}
            <div className="card">
              <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center mb-4">
                <Clock size={24} className="text-blue-600" />
              </div>
              <h3 className="text-xl font-bold mb-2">Real-Time Updates</h3>
              <p className="text-gray-600">
                Track your claim status in real-time with detailed updates and explanations at every step.
              </p>
            </div>

            {/* Feature 5 */}
            <div className="card">
              <div className="w-12 h-12 bg-purple-100 rounded-lg flex items-center justify-center mb-4">
                <CheckCircle2 size={24} className="text-purple-600" />
              </div>
              <h3 className="text-xl font-bold mb-2">Transparent Process</h3>
              <p className="text-gray-600">
                Understand exactly why your claim was approved or needs review with clear, plain-English explanations.
              </p>
            </div>

            {/* Feature 6 */}
            <div className="card">
              <div className="w-12 h-12 bg-pink-100 rounded-lg flex items-center justify-center mb-4">
                <Lock size={24} className="text-pink-600" />
              </div>
              <h3 className="text-xl font-bold mb-2">24/7 Available</h3>
              <p className="text-gray-600">
                Submit and track claims anytime, anywhere. Our service is available round the clock without any delays.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Technology Stack */}
      <section className="py-20 max-w-7xl mx-auto px-6">
        <h2 className="text-4xl font-bold text-gray-900 mb-12 text-center">Powered by Advanced Technology</h2>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-12">
          <div>
            <h3 className="text-2xl font-bold mb-6">Multimodal Deep Learning</h3>
            <ul className="space-y-4">
              <li className="flex gap-3">
                <span className="text-primary-600 font-bold">📷</span>
                <span className="text-gray-700"><strong>Visual Analysis:</strong> ResNet50 for injury & equipment verification</span>
              </li>
              <li className="flex gap-3">
                <span className="text-primary-600 font-bold">📝</span>
                <span className="text-gray-700"><strong>Text Analysis:</strong> DistilBERT for narrative consistency</span>
              </li>
              <li className="flex gap-3">
                <span className="text-primary-600 font-bold">📡</span>
                <span className="text-gray-700"><strong>GPS Validation:</strong> Bi-LSTM for flight path analysis</span>
              </li>
              <li className="flex gap-3">
                <span className="text-primary-600 font-bold">📊</span>
                <span className="text-gray-700"><strong>Tabular Analysis:</strong> TabNet for risk assessment</span>
              </li>
            </ul>
          </div>

          <div className="bg-gradient-to-br from-primary-50 to-primary-100 rounded-xl p-8">
            <h3 className="text-xl font-bold mb-4">Performance Metrics</h3>
            <div className="space-y-4">
              <div>
                <div className="flex justify-between mb-2">
                  <span className="font-medium">Accuracy</span>
                  <span className="font-bold text-primary-600">99.2%</span>
                </div>
                <div className="w-full bg-primary-200 rounded-full h-2">
                  <div className="bg-primary-600 h-2 rounded-full" style={{ width: '99.2%' }} />
                </div>
              </div>
              <div>
                <div className="flex justify-between mb-2">
                  <span className="font-medium">Recall Rate</span>
                  <span className="font-bold text-primary-600">96.8%</span>
                </div>
                <div className="w-full bg-primary-200 rounded-full h-2">
                  <div className="bg-primary-600 h-2 rounded-full" style={{ width: '96.8%' }} />
                </div>
              </div>
              <div>
                <div className="flex justify-between mb-2">
                  <span className="font-medium">Processing Speed</span>
                  <span className="font-bold text-primary-600">87ms</span>
                </div>
                <div className="w-full bg-primary-200 rounded-full h-2">
                  <div className="bg-primary-600 h-2 rounded-full" style={{ width: '87%' }} />
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="bg-gradient-to-r from-primary-600 to-primary-700 text-white py-20">
        <div className="max-w-4xl mx-auto px-6 text-center">
          <h2 className="text-4xl font-bold mb-4">Ready to Streamline Your Claims?</h2>
          <p className="text-xl text-primary-100 mb-8">
            Join thousands of users who trust InsureCheck for fast, fair, and transparent claim processing.
          </p>
          <a href="/submit-claim" className="inline-block px-8 py-4 bg-white text-primary-600 font-bold rounded-lg hover:bg-primary-50 transition">
            Submit Your First Claim Now
          </a>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-gray-900 text-gray-400 py-12">
        <div className="max-w-7xl mx-auto px-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-8 mb-8">
            <div>
              <h3 className="text-white font-bold mb-4">InsureCheck</h3>
              <p className="text-sm">Intelligent insurance claims processing powered by AI.</p>
            </div>
            <div>
              <h4 className="text-white font-semibold mb-4">Product</h4>
              <ul className="space-y-2 text-sm">
                <li><a href="#" className="hover:text-white">Features</a></li>
                <li><a href="#" className="hover:text-white">Pricing</a></li>
                <li><a href="#" className="hover:text-white">Security</a></li>
              </ul>
            </div>
            <div>
              <h4 className="text-white font-semibold mb-4">Company</h4>
              <ul className="space-y-2 text-sm">
                <li><a href="#" className="hover:text-white">About</a></li>
                <li><a href="#" className="hover:text-white">Blog</a></li>
                <li><a href="#" className="hover:text-white">Careers</a></li>
              </ul>
            </div>
            <div>
              <h4 className="text-white font-semibold mb-4">Legal</h4>
              <ul className="space-y-2 text-sm">
                <li><a href="#" className="hover:text-white">Privacy</a></li>
                <li><a href="#" className="hover:text-white">Terms</a></li>
                <li><a href="#" className="hover:text-white">Contact</a></li>
              </ul>
            </div>
          </div>
          <div className="border-t border-gray-700 pt-8 text-center text-sm">
            <p>&copy; 2026 InsureCheck. All rights reserved.</p>
          </div>
        </div>
      </footer>
    </div>
  )
}

export default LandingPage
