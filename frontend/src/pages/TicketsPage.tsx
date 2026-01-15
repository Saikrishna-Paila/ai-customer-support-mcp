import { useState, useEffect } from 'react'
import {
  Ticket,
  Search,
  Filter,
  AlertCircle,
  Clock,
  CheckCircle,
  ArrowUpCircle,
  User,
} from 'lucide-react'
import { format } from 'date-fns'
import clsx from 'clsx'

interface TicketItem {
  id: string
  subject: string
  description: string | null
  status: string
  priority: string
  category: string | null
  customer_id: string | null
  created_at: string
  updated_at: string | null
}

const statusConfig: Record<string, { color: string; icon: typeof Clock }> = {
  open: { color: 'text-blue-600 bg-blue-100', icon: Clock },
  in_progress: { color: 'text-yellow-600 bg-yellow-100', icon: Clock },
  resolved: { color: 'text-green-600 bg-green-100', icon: CheckCircle },
  escalated: { color: 'text-red-600 bg-red-100', icon: ArrowUpCircle },
  closed: { color: 'text-gray-600 bg-gray-100', icon: CheckCircle },
}

const priorityConfig: Record<string, string> = {
  low: 'text-gray-600 bg-gray-100',
  medium: 'text-blue-600 bg-blue-100',
  high: 'text-orange-600 bg-orange-100',
  urgent: 'text-red-600 bg-red-100',
}

export default function TicketsPage() {
  const [tickets, setTickets] = useState<TicketItem[]>([])
  const [loading, setLoading] = useState(true)
  const [searchQuery, setSearchQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState<string | null>(null)
  const [priorityFilter, setPriorityFilter] = useState<string | null>(null)

  useEffect(() => {
    fetchTickets()
  }, [statusFilter, priorityFilter])

  const fetchTickets = async () => {
    try {
      let url = '/api/tickets/'
      const params = new URLSearchParams()
      if (statusFilter) params.append('status', statusFilter)
      if (priorityFilter) params.append('priority', priorityFilter)
      if (params.toString()) url += `?${params.toString()}`

      const response = await fetch(url)
      if (response.ok) {
        const data = await response.json()
        setTickets(data)
      }
    } catch (error) {
      console.error('Failed to fetch tickets:', error)
      // Mock data
      setTickets([
        {
          id: 'TKT-001',
          subject: 'Unable to login to my account',
          description:
            'Customer is experiencing repeated login failures despite correct credentials.',
          status: 'open',
          priority: 'high',
          category: 'account',
          customer_id: 'cust_001',
          created_at: '2025-01-15T10:30:00Z',
          updated_at: null,
        },
        {
          id: 'TKT-002',
          subject: 'Billing discrepancy on last invoice',
          description:
            'Customer was charged twice for the same subscription period.',
          status: 'in_progress',
          priority: 'urgent',
          category: 'billing',
          customer_id: 'cust_002',
          created_at: '2025-01-14T15:45:00Z',
          updated_at: '2025-01-15T09:00:00Z',
        },
        {
          id: 'TKT-003',
          subject: 'Feature request: Dark mode',
          description: 'Customer requesting dark mode option for the dashboard.',
          status: 'resolved',
          priority: 'low',
          category: 'feature',
          customer_id: 'cust_003',
          created_at: '2025-01-12T08:20:00Z',
          updated_at: '2025-01-13T14:30:00Z',
        },
        {
          id: 'TKT-004',
          subject: 'Integration not working with Slack',
          description: 'Webhook notifications are not being sent to Slack channel.',
          status: 'escalated',
          priority: 'high',
          category: 'integration',
          customer_id: 'cust_004',
          created_at: '2025-01-10T11:00:00Z',
          updated_at: '2025-01-11T16:45:00Z',
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  const filteredTickets = tickets.filter((ticket) =>
    ticket.subject.toLowerCase().includes(searchQuery.toLowerCase())
  )

  const statuses = ['open', 'in_progress', 'resolved', 'escalated', 'closed']
  const priorities = ['low', 'medium', 'high', 'urgent']

  return (
    <div className="flex-1 p-6 overflow-auto">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-2xl font-bold text-gray-900">Support Tickets</h1>
          <p className="text-gray-500">Manage and track customer support tickets</p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <div className="bg-white rounded-xl p-4 border">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                <Clock className="w-5 h-5 text-blue-600" />
              </div>
              <div>
                <p className="text-2xl font-bold text-gray-900">
                  {tickets.filter((t) => t.status === 'open').length}
                </p>
                <p className="text-sm text-gray-500">Open</p>
              </div>
            </div>
          </div>
          <div className="bg-white rounded-xl p-4 border">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
                <Clock className="w-5 h-5 text-yellow-600" />
              </div>
              <div>
                <p className="text-2xl font-bold text-gray-900">
                  {tickets.filter((t) => t.status === 'in_progress').length}
                </p>
                <p className="text-sm text-gray-500">In Progress</p>
              </div>
            </div>
          </div>
          <div className="bg-white rounded-xl p-4 border">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-red-100 rounded-lg flex items-center justify-center">
                <ArrowUpCircle className="w-5 h-5 text-red-600" />
              </div>
              <div>
                <p className="text-2xl font-bold text-gray-900">
                  {tickets.filter((t) => t.status === 'escalated').length}
                </p>
                <p className="text-sm text-gray-500">Escalated</p>
              </div>
            </div>
          </div>
          <div className="bg-white rounded-xl p-4 border">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
                <CheckCircle className="w-5 h-5 text-green-600" />
              </div>
              <div>
                <p className="text-2xl font-bold text-gray-900">
                  {tickets.filter((t) => t.status === 'resolved').length}
                </p>
                <p className="text-sm text-gray-500">Resolved</p>
              </div>
            </div>
          </div>
        </div>

        {/* Search and filters */}
        <div className="bg-white rounded-xl p-4 border shadow-sm mb-6">
          <div className="flex flex-col lg:flex-row gap-4">
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
              <input
                type="text"
                placeholder="Search tickets..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-10 pr-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
              />
            </div>
            <div className="flex gap-4">
              <select
                value={statusFilter || ''}
                onChange={(e) => setStatusFilter(e.target.value || null)}
                className="px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
              >
                <option value="">All Status</option>
                {statuses.map((status) => (
                  <option key={status} value={status}>
                    {status.replace('_', ' ')}
                  </option>
                ))}
              </select>
              <select
                value={priorityFilter || ''}
                onChange={(e) => setPriorityFilter(e.target.value || null)}
                className="px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
              >
                <option value="">All Priority</option>
                {priorities.map((priority) => (
                  <option key={priority} value={priority}>
                    {priority}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>

        {/* Tickets list */}
        {loading ? (
          <div className="flex items-center justify-center py-12">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
          </div>
        ) : (
          <div className="space-y-4">
            {filteredTickets.map((ticket) => {
              const StatusIcon = statusConfig[ticket.status]?.icon || Clock

              return (
                <div
                  key={ticket.id}
                  className="bg-white rounded-xl p-6 border shadow-sm hover:shadow-md transition-shadow"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-3 mb-2">
                        <span className="text-sm font-mono text-gray-500">
                          {ticket.id}
                        </span>
                        <span
                          className={clsx(
                            'px-2 py-1 rounded text-xs font-medium capitalize',
                            statusConfig[ticket.status]?.color
                          )}
                        >
                          <StatusIcon className="w-3 h-3 inline mr-1" />
                          {ticket.status.replace('_', ' ')}
                        </span>
                        <span
                          className={clsx(
                            'px-2 py-1 rounded text-xs font-medium capitalize',
                            priorityConfig[ticket.priority]
                          )}
                        >
                          {ticket.priority}
                        </span>
                      </div>
                      <h3 className="text-lg font-semibold text-gray-900 mb-2">
                        {ticket.subject}
                      </h3>
                      {ticket.description && (
                        <p className="text-gray-600 mb-3 line-clamp-2">
                          {ticket.description}
                        </p>
                      )}
                      <div className="flex items-center gap-4 text-sm text-gray-500">
                        {ticket.category && (
                          <span className="bg-gray-100 px-2 py-1 rounded capitalize">
                            {ticket.category}
                          </span>
                        )}
                        <span className="flex items-center gap-1">
                          <Clock className="w-4 h-4" />
                          {format(new Date(ticket.created_at), 'MMM d, yyyy h:mm a')}
                        </span>
                        {ticket.customer_id && (
                          <span className="flex items-center gap-1">
                            <User className="w-4 h-4" />
                            {ticket.customer_id}
                          </span>
                        )}
                      </div>
                    </div>
                    <button className="px-4 py-2 text-sm font-medium text-primary-600 hover:bg-primary-50 rounded-lg transition-colors">
                      View Details
                    </button>
                  </div>
                </div>
              )
            })}

            {filteredTickets.length === 0 && (
              <div className="text-center py-12">
                <Ticket className="w-12 h-12 text-gray-300 mx-auto mb-4" />
                <p className="text-gray-500">No tickets found</p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
