import { useState, useRef, useEffect } from 'react'
import { askCopilot } from '../services/api'
import Card from '../components/Card'
import Badge from '../components/Badge'
import { Send, Bot, User, Lightbulb } from 'lucide-react'

const exampleQuestions = [
  "What is our alert noise level?",
  "Which hosts are most risky?",
  "What is our MITRE coverage?",
  "Are we compliant with ISO 27001?",
  "Which alerts should we suppress?",
  "What attacks are happening now?",
  "What is our security posture?",
  "Why is Fidelis-web-admin risky?"
]

export default function Copilot() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const messagesEndRef = useRef(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const handleSend = async (question = input) => {
    if (!question.trim() || loading) return

    const userMessage = { role: 'user', content: question }
    setMessages(prev => [...prev, userMessage])
    setInput('')
    setLoading(true)

    try {
      const response = await askCopilot(question)
      const { answer, recommendations } = response.data

      const botMessage = {
        role: 'assistant',
        content: answer,
        recommendations: recommendations || []
      }
      setMessages(prev => [...prev, botMessage])
    } catch (error) {
      const errorMessage = {
        role: 'assistant',
        content: `Error: ${error.message}. Please try again.`,
        error: true
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setLoading(false)
    }
  }

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="h-full flex flex-col space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-white mb-2">SOC AI Copilot</h1>
        <p className="text-gray-400">Ask questions about your security posture in natural language</p>
      </div>

      <div className="flex-1 grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Chat Interface */}
        <div className="lg:col-span-2 flex flex-col">
          <Card title="Chat">
            <div className="flex flex-col h-[600px]">
              {/* Messages */}
              <div className="flex-1 overflow-y-auto space-y-4 mb-4">
                {messages.length === 0 && (
                  <div className="text-center text-gray-400 py-12">
                    <Bot size={48} className="mx-auto mb-4 opacity-50" />
                    <p>Ask me anything about your SOC environment</p>
                  </div>
                )}

                {messages.map((message, index) => (
                  <div key={index} className={`flex gap-3 ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                    {message.role === 'assistant' && (
                      <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center flex-shrink-0">
                        <Bot size={18} />
                      </div>
                    )}
                    
                    <div className={`max-w-[80%] ${message.role === 'user' ? 'order-first' : ''}`}>
                      <div className={`rounded-lg p-4 ${
                        message.role === 'user' 
                          ? 'bg-primary text-white' 
                          : message.error
                          ? 'bg-red-500/20 border border-red-500/50 text-red-300'
                          : 'bg-gray-800 text-gray-100'
                      }`}>
                        <pre className="whitespace-pre-wrap font-sans text-sm">{message.content}</pre>
                      </div>

                      {/* Recommendations */}
                      {message.recommendations && message.recommendations.length > 0 && (
                        <div className="mt-3 space-y-2">
                          <p className="text-xs text-gray-400 font-medium">📋 Recommendations:</p>
                          {message.recommendations.map((rec, idx) => (
                            <div key={idx} className="bg-gray-800/50 border border-gray-700 rounded-lg p-3">
                              <div className="flex items-start gap-2">
                                <Badge variant={rec.priority}>{rec.priority.toUpperCase()}</Badge>
                                <div className="flex-1">
                                  <p className="text-sm text-white">{rec.action}</p>
                                  <p className="text-xs text-gray-400 mt-1">Impact: {rec.impact}</p>
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>

                    {message.role === 'user' && (
                      <div className="w-8 h-8 rounded-full bg-gray-700 flex items-center justify-center flex-shrink-0">
                        <User size={18} />
                      </div>
                    )}
                  </div>
                ))}

                {loading && (
                  <div className="flex gap-3">
                    <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center">
                      <Bot size={18} />
                    </div>
                    <div className="bg-gray-800 rounded-lg p-4">
                      <div className="flex gap-2">
                        <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce"></div>
                        <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                        <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '0.4s' }}></div>
                      </div>
                    </div>
                  </div>
                )}

                <div ref={messagesEndRef} />
              </div>

              {/* Input */}
              <div className="flex gap-2">
                <input
                  type="text"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyPress={handleKeyPress}
                  placeholder="Ask a question..."
                  disabled={loading}
                  className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:border-primary disabled:opacity-50"
                />
                <button
                  onClick={() => handleSend()}
                  disabled={loading || !input.trim()}
                  className="px-6 py-3 bg-primary hover:bg-blue-600 rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <Send size={20} />
                </button>
              </div>
            </div>
          </Card>
        </div>

        {/* Example Questions */}
        <div>
          <Card title={
            <div className="flex items-center gap-2">
              <Lightbulb size={18} />
              <span>Example Questions</span>
            </div>
          }>
            <div className="space-y-2">
              {exampleQuestions.map((question, index) => (
                <button
                  key={index}
                  onClick={() => handleSend(question)}
                  disabled={loading}
                  className="w-full text-left p-3 bg-gray-800 hover:bg-gray-700 rounded-lg transition-colors text-sm text-gray-300 disabled:opacity-50"
                >
                  {question}
                </button>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </div>
  )
}
