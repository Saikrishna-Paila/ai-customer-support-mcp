import { useState, useEffect, useRef } from 'react'
import {
  Search,
  Plus,
  BookOpen,
  Tag,
  Eye,
  ThumbsUp,
  Edit,
  Trash2,
  Upload,
  FileText,
  X,
} from 'lucide-react'
import toast from 'react-hot-toast'

interface Article {
  id: string
  title: string
  content: string
  category: string | null
  tags: string[]
  is_published: boolean
  view_count: number
  helpful_count: number
  created_at: string
}

export default function KnowledgePage() {
  const [articles, setArticles] = useState<Article[]>([])
  const [loading, setLoading] = useState(true)
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null)
  const [showAddModal, setShowAddModal] = useState(false)
  const [uploadMode, setUploadMode] = useState<'file' | 'text'>('file')
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [dragActive, setDragActive] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [newArticle, setNewArticle] = useState({
    title: '',
    content: '',
    category: '',
    tags: '',
  })

  useEffect(() => {
    fetchArticles()
  }, [selectedCategory])

  const fetchArticles = async () => {
    try {
      let url = '/api/knowledge/articles'
      if (selectedCategory) {
        url += `?category=${selectedCategory}`
      }
      const response = await fetch(url)
      if (response.ok) {
        const data = await response.json()
        setArticles(data)
      }
    } catch (error) {
      console.error('Failed to fetch articles:', error)
      // Mock data
      setArticles([
        {
          id: '1',
          title: 'Getting Started Guide',
          content:
            'Welcome to our platform! This guide will help you get started with all the basic features...',
          category: 'guides',
          tags: ['getting-started', 'basics'],
          is_published: true,
          view_count: 245,
          helpful_count: 89,
          created_at: '2025-01-10T10:00:00Z',
        },
        {
          id: '2',
          title: 'Troubleshooting Common Issues',
          content:
            'If you encounter any issues, here are some common solutions that might help...',
          category: 'troubleshooting',
          tags: ['issues', 'help'],
          is_published: true,
          view_count: 189,
          helpful_count: 67,
          created_at: '2025-01-08T14:30:00Z',
        },
        {
          id: '3',
          title: 'Billing & Payments FAQ',
          content:
            'Find answers to common questions about billing, payments, and subscriptions...',
          category: 'billing',
          tags: ['billing', 'payments', 'faq'],
          is_published: true,
          view_count: 156,
          helpful_count: 45,
          created_at: '2025-01-05T09:15:00Z',
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  const handleAddArticle = async () => {
    try {
      const response = await fetch('/api/knowledge/articles', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: newArticle.title,
          content: newArticle.content,
          category: newArticle.category || null,
          tags: newArticle.tags.split(',').map((t) => t.trim()).filter(Boolean),
        }),
      })

      if (response.ok) {
        toast.success('Article created successfully!')
        setShowAddModal(false)
        setNewArticle({ title: '', content: '', category: '', tags: '' })
        fetchArticles()
      }
    } catch (error) {
      toast.error('Failed to create article')
    }
  }

  const handleFileUpload = async () => {
    if (!selectedFile) {
      toast.error('Please select a file')
      return
    }

    setUploading(true)
    try {
      const formData = new FormData()
      formData.append('file', selectedFile)
      if (newArticle.title) formData.append('title', newArticle.title)
      if (newArticle.category) formData.append('category', newArticle.category)
      if (newArticle.tags) formData.append('tags', newArticle.tags)

      const response = await fetch('/api/knowledge/upload', {
        method: 'POST',
        body: formData,
      })

      if (response.ok) {
        const result = await response.json()
        toast.success(`Document uploaded! Created ${result.chunks_created} chunks.`)
        setShowAddModal(false)
        setSelectedFile(null)
        setNewArticle({ title: '', content: '', category: '', tags: '' })
        fetchArticles()
      } else {
        const error = await response.json()
        toast.error(error.detail || 'Upload failed')
      }
    } catch (error) {
      toast.error('Failed to upload document')
    } finally {
      setUploading(false)
    }
  }

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true)
    } else if (e.type === 'dragleave') {
      setDragActive(false)
    }
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const file = e.dataTransfer.files[0]
      if (isValidFileType(file)) {
        setSelectedFile(file)
        if (!newArticle.title) {
          setNewArticle({ ...newArticle, title: file.name.replace(/\.[^/.]+$/, '') })
        }
      } else {
        toast.error('Invalid file type. Please upload PDF, DOCX, TXT, or MD files.')
      }
    }
  }

  const isValidFileType = (file: File) => {
    const validTypes = ['.pdf', '.docx', '.doc', '.txt', '.md']
    return validTypes.some(type => file.name.toLowerCase().endsWith(type))
  }

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0]
      if (isValidFileType(file)) {
        setSelectedFile(file)
        if (!newArticle.title) {
          setNewArticle({ ...newArticle, title: file.name.replace(/\.[^/.]+$/, '') })
        }
      } else {
        toast.error('Invalid file type. Please upload PDF, DOCX, TXT, or MD files.')
      }
    }
  }

  const filteredArticles = articles.filter((article) =>
    article.title.toLowerCase().includes(searchQuery.toLowerCase())
  )

  const categories = ['guides', 'troubleshooting', 'billing', 'features', 'api']

  return (
    <div className="flex-1 p-6 overflow-auto">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Knowledge Base</h1>
            <p className="text-gray-500">
              Manage your support articles and documentation
            </p>
          </div>
          <button
            onClick={() => setShowAddModal(true)}
            className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
          >
            <Plus className="w-4 h-4" />
            Add Article
          </button>
        </div>

        {/* Search and filters */}
        <div className="bg-white rounded-xl p-4 border shadow-sm mb-6">
          <div className="flex flex-col md:flex-row gap-4">
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
              <input
                type="text"
                placeholder="Search articles..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-10 pr-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
              />
            </div>
            <div className="flex gap-2 flex-wrap">
              <button
                onClick={() => setSelectedCategory(null)}
                className={`px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                  !selectedCategory
                    ? 'bg-primary-100 text-primary-700'
                    : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                }`}
              >
                All
              </button>
              {categories.map((cat) => (
                <button
                  key={cat}
                  onClick={() => setSelectedCategory(cat)}
                  className={`px-3 py-2 rounded-lg text-sm font-medium capitalize transition-colors ${
                    selectedCategory === cat
                      ? 'bg-primary-100 text-primary-700'
                      : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Articles list */}
        {loading ? (
          <div className="flex items-center justify-center py-12">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
          </div>
        ) : (
          <div className="space-y-4">
            {filteredArticles.map((article) => (
              <div
                key={article.id}
                className="bg-white rounded-xl p-6 border shadow-sm hover:shadow-md transition-shadow"
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-2">
                      <BookOpen className="w-5 h-5 text-primary-600" />
                      <h3 className="text-lg font-semibold text-gray-900">
                        {article.title}
                      </h3>
                    </div>
                    <p className="text-gray-600 mb-3 line-clamp-2">
                      {article.content}
                    </p>
                    <div className="flex items-center gap-4 text-sm text-gray-500">
                      {article.category && (
                        <span className="flex items-center gap-1 bg-gray-100 px-2 py-1 rounded capitalize">
                          <Tag className="w-3 h-3" />
                          {article.category}
                        </span>
                      )}
                      <span className="flex items-center gap-1">
                        <Eye className="w-4 h-4" />
                        {article.view_count} views
                      </span>
                      <span className="flex items-center gap-1">
                        <ThumbsUp className="w-4 h-4" />
                        {article.helpful_count} helpful
                      </span>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button className="p-2 text-gray-400 hover:text-primary-600 transition-colors">
                      <Edit className="w-5 h-5" />
                    </button>
                    <button className="p-2 text-gray-400 hover:text-red-600 transition-colors">
                      <Trash2 className="w-5 h-5" />
                    </button>
                  </div>
                </div>
              </div>
            ))}

            {filteredArticles.length === 0 && (
              <div className="text-center py-12">
                <BookOpen className="w-12 h-12 text-gray-300 mx-auto mb-4" />
                <p className="text-gray-500">No articles found</p>
              </div>
            )}
          </div>
        )}

        {/* Add Article Modal */}
        {showAddModal && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div className="bg-white rounded-xl p-6 w-full max-w-lg mx-4 max-h-[90vh] overflow-y-auto">
              <h2 className="text-xl font-bold text-gray-900 mb-4">
                Add New Article
              </h2>

              {/* Mode Toggle */}
              <div className="flex gap-2 mb-4 p-1 bg-gray-100 rounded-lg">
                <button
                  onClick={() => setUploadMode('file')}
                  className={`flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                    uploadMode === 'file'
                      ? 'bg-white text-primary-700 shadow-sm'
                      : 'text-gray-600 hover:text-gray-900'
                  }`}
                >
                  <Upload className="w-4 h-4" />
                  Upload File
                </button>
                <button
                  onClick={() => setUploadMode('text')}
                  className={`flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                    uploadMode === 'text'
                      ? 'bg-white text-primary-700 shadow-sm'
                      : 'text-gray-600 hover:text-gray-900'
                  }`}
                >
                  <FileText className="w-4 h-4" />
                  Write Content
                </button>
              </div>

              <div className="space-y-4">
                {/* File Upload Area */}
                {uploadMode === 'file' && (
                  <div
                    onDragEnter={handleDrag}
                    onDragLeave={handleDrag}
                    onDragOver={handleDrag}
                    onDrop={handleDrop}
                    className={`border-2 border-dashed rounded-lg p-6 text-center transition-colors ${
                      dragActive
                        ? 'border-primary-500 bg-primary-50'
                        : selectedFile
                        ? 'border-green-500 bg-green-50'
                        : 'border-gray-300 hover:border-gray-400'
                    }`}
                  >
                    <input
                      ref={fileInputRef}
                      type="file"
                      accept=".pdf,.docx,.doc,.txt,.md"
                      onChange={handleFileSelect}
                      className="hidden"
                    />

                    {selectedFile ? (
                      <div className="flex items-center justify-center gap-3">
                        <FileText className="w-8 h-8 text-green-600" />
                        <div className="text-left">
                          <p className="font-medium text-gray-900">{selectedFile.name}</p>
                          <p className="text-sm text-gray-500">
                            {(selectedFile.size / 1024).toFixed(1)} KB
                          </p>
                        </div>
                        <button
                          onClick={() => setSelectedFile(null)}
                          className="p-1 text-gray-400 hover:text-red-600"
                        >
                          <X className="w-5 h-5" />
                        </button>
                      </div>
                    ) : (
                      <>
                        <Upload className="w-10 h-10 text-gray-400 mx-auto mb-3" />
                        <p className="text-gray-600 mb-2">
                          Drag and drop your file here, or{' '}
                          <button
                            onClick={() => fileInputRef.current?.click()}
                            className="text-primary-600 font-medium hover:underline"
                          >
                            browse
                          </button>
                        </p>
                        <p className="text-sm text-gray-400">
                          Supports PDF, DOCX, TXT, MD files
                        </p>
                      </>
                    )}
                  </div>
                )}

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Title
                  </label>
                  <input
                    type="text"
                    value={newArticle.title}
                    onChange={(e) =>
                      setNewArticle({ ...newArticle, title: e.target.value })
                    }
                    className="w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
                    placeholder="Article title"
                  />
                </div>

                {/* Content textarea only for text mode */}
                {uploadMode === 'text' && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Content
                    </label>
                    <textarea
                      value={newArticle.content}
                      onChange={(e) =>
                        setNewArticle({ ...newArticle, content: e.target.value })
                      }
                      className="w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
                      rows={6}
                      placeholder="Article content..."
                    />
                  </div>
                )}

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Category
                  </label>
                  <select
                    value={newArticle.category}
                    onChange={(e) =>
                      setNewArticle({ ...newArticle, category: e.target.value })
                    }
                    className="w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
                  >
                    <option value="">Select category</option>
                    {categories.map((cat) => (
                      <option key={cat} value={cat}>
                        {cat}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Tags (comma separated)
                  </label>
                  <input
                    type="text"
                    value={newArticle.tags}
                    onChange={(e) =>
                      setNewArticle({ ...newArticle, tags: e.target.value })
                    }
                    className="w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
                    placeholder="tag1, tag2, tag3"
                  />
                </div>
              </div>
              <div className="flex justify-end gap-3 mt-6">
                <button
                  onClick={() => {
                    setShowAddModal(false)
                    setSelectedFile(null)
                    setUploadMode('file')
                  }}
                  className="px-4 py-2 text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
                >
                  Cancel
                </button>
                {uploadMode === 'file' ? (
                  <button
                    onClick={handleFileUpload}
                    disabled={!selectedFile || uploading}
                    className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors disabled:opacity-50 flex items-center gap-2"
                  >
                    {uploading ? (
                      <>
                        <div className="animate-spin rounded-full h-4 w-4 border-2 border-white border-t-transparent"></div>
                        Uploading...
                      </>
                    ) : (
                      <>
                        <Upload className="w-4 h-4" />
                        Upload Document
                      </>
                    )}
                  </button>
                ) : (
                  <button
                    onClick={handleAddArticle}
                    disabled={!newArticle.title || !newArticle.content}
                    className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors disabled:opacity-50"
                  >
                    Create Article
                  </button>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
