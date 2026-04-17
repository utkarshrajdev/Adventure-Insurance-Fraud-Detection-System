import React from 'react'
import { Menu, X, LogOut, Home, FileText, BarChart3 } from 'lucide-react'
import { useState } from 'react'

interface NavigationProps {
  user?: { name: string; email: string }
}

const Navigation: React.FC<NavigationProps> = ({ user }) => {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  return (
    <nav className="bg-white border-b border-neutral-200 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          {/* Logo */}
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-primary-500 rounded-lg flex items-center justify-center">
              <span className="text-white font-bold">IC</span>
            </div>
            <h1 className="text-xl font-bold text-gray-900">InsureCheck</h1>
          </div>

          {/* Desktop Navigation */}
          <div className="hidden md:flex items-center gap-8">
            <a href="/" className="flex items-center gap-2 text-gray-700 hover:text-primary-600 font-medium">
              <Home size={18} />
              Dashboard
            </a>
            <a href="/claims" className="flex items-center gap-2 text-gray-700 hover:text-primary-600 font-medium">
              <FileText size={18} />
              Claims
            </a>
            <a href="/analytics" className="flex items-center gap-2 text-gray-700 hover:text-primary-600 font-medium">
              <BarChart3 size={18} />
              Analytics
            </a>
          </div>

          {/* User Profile */}
          <div className="hidden md:flex items-center gap-4">
            {user && (
              <div className="text-right">
                <p className="text-sm font-medium text-gray-900">{user.name}</p>
                <p className="text-xs text-gray-500">{user.email}</p>
              </div>
            )}
            <button className="p-2 hover:bg-gray-100 rounded-lg">
              <LogOut size={18} className="text-gray-700" />
            </button>
          </div>

          {/* Mobile Menu Toggle */}
          <button
            className="md:hidden p-2 hover:bg-gray-100 rounded-lg"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          >
            {mobileMenuOpen ? <X size={24} /> : <Menu size={24} />}
          </button>
        </div>

        {/* Mobile Menu */}
        {mobileMenuOpen && (
          <div className="md:hidden pb-4 space-y-2">
            <a href="/" className="block px-4 py-2 text-gray-700 hover:bg-gray-100 rounded-lg">
              Dashboard
            </a>
            <a href="/claims" className="block px-4 py-2 text-gray-700 hover:bg-gray-100 rounded-lg">
              Claims
            </a>
            <a href="/analytics" className="block px-4 py-2 text-gray-700 hover:bg-gray-100 rounded-lg">
              Analytics
            </a>
          </div>
        )}
      </div>
    </nav>
  )
}

export default Navigation
