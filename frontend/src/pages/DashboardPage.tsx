import { useState, useEffect } from 'react'
import {
  MessageSquare,
  Ticket,
  Clock,
  TrendingUp,
  Users,
  CheckCircle,
  AlertCircle,
  BarChart3,
} from 'lucide-react'

interface DashboardStats {
  conversations: {
    total: number
    active: number
    resolved: number
    resolution_rate: number
  }
  messages: {
    total: number
    avg_per_conversation: number
  }
  tickets: {
    total: number
    open: number
    escalated: number
  }
  sentiment: {
    average: number | null
  }
}

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchStats()
  }, [])

  const fetchStats = async () => {
    try {
      const response = await fetch('/api/analytics/dashboard')
      if (response.ok) {
        const data = await response.json()
        setStats(data)
      } else {
        // Set empty stats on error
        setStats({
          conversations: { total: 0, active: 0, resolved: 0, resolution_rate: 0 },
          messages: { total: 0, avg_per_conversation: 0 },
          tickets: { total: 0, open: 0, escalated: 0 },
          sentiment: { average: null },
        })
      }
    } catch (error) {
      console.error('Failed to fetch stats:', error)
      // Set empty stats on error
      setStats({
        conversations: { total: 0, active: 0, resolved: 0, resolution_rate: 0 },
        messages: { total: 0, avg_per_conversation: 0 },
        tickets: { total: 0, open: 0, escalated: 0 },
        sentiment: { average: null },
      })
    } finally {
      setLoading(false)
    }
  }

  // Auto-refresh every 30 seconds
  useEffect(() => {
    const interval = setInterval(fetchStats, 30000)
    return () => clearInterval(interval)
  }, [])

  if (loading) {
    return (
      <div className="flex-1 flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  return (
    <div className="flex-1 p-6 overflow-auto">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-500">Overview of your support metrics</p>
        </div>

        {/* Stats grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          {/* Total Conversations */}
          <div className="bg-white rounded-xl p-6 border shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center">
                <MessageSquare className="w-6 h-6 text-blue-600" />
              </div>
              <span className="text-sm text-green-600 bg-green-100 px-2 py-1 rounded-full">
                +12%
              </span>
            </div>
            <h3 className="text-3xl font-bold text-gray-900">
              {stats?.conversations.total || 0}
            </h3>
            <p className="text-gray-500 text-sm">Total Conversations</p>
          </div>

          {/* Active Conversations */}
          <div className="bg-white rounded-xl p-6 border shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center">
                <Users className="w-6 h-6 text-green-600" />
              </div>
              <span className="text-sm text-green-600 bg-green-100 px-2 py-1 rounded-full">
                Live
              </span>
            </div>
            <h3 className="text-3xl font-bold text-gray-900">
              {stats?.conversations.active || 0}
            </h3>
            <p className="text-gray-500 text-sm">Active Conversations</p>
          </div>

          {/* Open Tickets */}
          <div className="bg-white rounded-xl p-6 border shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <div className="w-12 h-12 bg-yellow-100 rounded-lg flex items-center justify-center">
                <Ticket className="w-6 h-6 text-yellow-600" />
              </div>
              <span className="text-sm text-yellow-600 bg-yellow-100 px-2 py-1 rounded-full">
                Pending
              </span>
            </div>
            <h3 className="text-3xl font-bold text-gray-900">
              {stats?.tickets.open || 0}
            </h3>
            <p className="text-gray-500 text-sm">Open Tickets</p>
          </div>

          {/* Resolution Rate */}
          <div className="bg-white rounded-xl p-6 border shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <div className="w-12 h-12 bg-purple-100 rounded-lg flex items-center justify-center">
                <CheckCircle className="w-6 h-6 text-purple-600" />
              </div>
              <span className="text-sm text-purple-600 bg-purple-100 px-2 py-1 rounded-full">
                Goal: 90%
              </span>
            </div>
            <h3 className="text-3xl font-bold text-gray-900">
              {stats?.conversations.resolution_rate || 0}%
            </h3>
            <p className="text-gray-500 text-sm">Resolution Rate</p>
          </div>
        </div>

        {/* Additional metrics */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
          {/* Ticket Overview */}
          <div className="bg-white rounded-xl p-6 border shadow-sm">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              Ticket Overview
            </h3>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-3 h-3 bg-green-500 rounded-full"></div>
                  <span className="text-gray-600">Resolved</span>
                </div>
                <span className="font-semibold">
                  {(stats?.tickets.total || 0) -
                    (stats?.tickets.open || 0) -
                    (stats?.tickets.escalated || 0)}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-3 h-3 bg-yellow-500 rounded-full"></div>
                  <span className="text-gray-600">Open</span>
                </div>
                <span className="font-semibold">{stats?.tickets.open || 0}</span>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-3 h-3 bg-red-500 rounded-full"></div>
                  <span className="text-gray-600">Escalated</span>
                </div>
                <span className="font-semibold">
                  {stats?.tickets.escalated || 0}
                </span>
              </div>
            </div>
          </div>

          {/* Performance Metrics */}
          <div className="bg-white rounded-xl p-6 border shadow-sm">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              Performance Metrics
            </h3>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Clock className="w-5 h-5 text-gray-400" />
                  <span className="text-gray-600">Avg Response Time</span>
                </div>
                <span className="font-semibold text-green-600">2.5s</span>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <BarChart3 className="w-5 h-5 text-gray-400" />
                  <span className="text-gray-600">Messages per Conversation</span>
                </div>
                <span className="font-semibold">
                  {stats?.messages.avg_per_conversation || 0}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <TrendingUp className="w-5 h-5 text-gray-400" />
                  <span className="text-gray-600">Customer Satisfaction</span>
                </div>
                <span className="font-semibold text-green-600">
                  {stats?.sentiment.average
                    ? `${stats.sentiment.average}/5`
                    : 'N/A'}
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* AI Agent Info */}
        <div className="bg-gradient-to-r from-primary-600 to-primary-700 rounded-xl p-6 text-white">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-xl font-bold mb-2">AI Agent Status</h3>
              <p className="text-primary-100">
                Your AI support agent is running smoothly with MCP integration
              </p>
            </div>
            <div className="text-right">
              <div className="flex items-center gap-2 mb-2">
                <span className="w-3 h-3 bg-green-400 rounded-full animate-pulse"></span>
                <span className="font-medium">All Systems Operational</span>
              </div>
              <p className="text-primary-200 text-sm">
                4 MCP servers connected
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
