import React, { useState } from 'react'
import { Send } from 'lucide-react'
import clsx from 'clsx'

export default function QuestionComposer({ onSubmit }) {
  const [query, setQuery] = useState('')

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!query.trim()) return
    onSubmit(query.trim())
    setQuery('')
  }

  const onKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit(e)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="relative max-w-4xl mx-auto">
      <textarea
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        onKeyDown={onKeyDown}
        placeholder="Ask a question about your sources (e.g., 'Why did revenue decline?')"
        className="w-full bg-white border-2 border-[#0B3D2E] p-3 pr-12 rounded-none resize-none focus:outline-none focus:ring-0 focus:border-[#C75B12] min-h-[60px] max-h-[200px] shadow-[2px_2px_0px_0px_#C75B12] text-sm text-[#1F1F1F]"
        rows={1}
      />
      <button
        type="submit"
        disabled={!query.trim()}
        className={clsx(
          "absolute right-2 bottom-2 p-1.5 transition-colors",
          query.trim() ? "bg-[#0B3D2E] text-white hover:bg-[#C75B12]" : "bg-gray-200 text-gray-400 cursor-not-allowed"
        )}
      >
        <Send size={16} />
      </button>
    </form>
  )
}
