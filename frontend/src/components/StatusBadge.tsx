import React from 'react'
import { CheckCircle2, AlertCircle, XCircle, Clock } from 'lucide-react'

interface StatusBadgeProps {
  status: 'submitted' | 'processing' | 'approved' | 'rejected' | 'needs_review'
}

const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  const configs = {
    submitted: {
      icon: Clock,
      label: 'Submitted',
      colors: 'bg-blue-50 text-blue-700 border-blue-200',
    },
    processing: {
      icon: Clock,
      label: 'Processing',
      colors: 'bg-yellow-50 text-yellow-700 border-yellow-200',
    },
    approved: {
      icon: CheckCircle2,
      label: 'Approved',
      colors: 'bg-green-50 text-green-700 border-green-200',
    },
    rejected: {
      icon: XCircle,
      label: 'Rejected',
      colors: 'bg-red-50 text-red-700 border-red-200',
    },
    needs_review: {
      icon: AlertCircle,
      label: 'Needs Review',
      colors: 'bg-orange-50 text-orange-700 border-orange-200',
    },
  }

  const config = configs[status]
  const Icon = config.icon

  return (
    <div className={`inline-flex items-center gap-2 px-3 py-2 rounded-lg border font-medium text-sm ${config.colors}`}>
      <Icon size={16} />
      {config.label}
    </div>
  )
}

export default StatusBadge
