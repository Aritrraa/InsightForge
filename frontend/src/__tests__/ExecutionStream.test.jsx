import React from 'react'
import { render, screen, waitFor, act } from '@testing-library/react'
import '@testing-library/jest-dom'
import { vi, describe, it, expect } from 'vitest'
import { subscribeToExecution } from '../services/sse/executionStream'
import * as api from '../services/api/workspace'

vi.mock('../services/api/workspace', () => ({
  getExecution: vi.fn()
}))

describe('Execution Stream & Fallback', () => {
  it('falls back to polling on SSE error and cleans up on terminal state', async () => {
    vi.useFakeTimers()
    const callbacks = {
      onEvent: vi.fn(),
      onComplete: vi.fn(),
      onError: vi.fn()
    }
    
    // Mock EventSource globally
    class MockEventSource {
      constructor() {
        setTimeout(() => this.onerror(new Error("Network Error")), 10)
      }
      close = vi.fn()
    }
    global.EventSource = MockEventSource

    api.getExecution.mockResolvedValueOnce({ status: 'RUNNING' })
                    .mockResolvedValueOnce({ status: 'PARTIAL' })

    const unsubscribe = subscribeToExecution('exec-1', callbacks)

    await act(async () => {
      vi.advanceTimersByTime(20)
    })

    expect(callbacks.onError).toHaveBeenCalled()
    
    // Fast forward for poll interval
    await act(async () => {
      vi.advanceTimersByTime(2000)
    })
    
    expect(api.getExecution).toHaveBeenCalledTimes(1)
    expect(callbacks.onEvent).toHaveBeenCalledWith({ status: 'RUNNING' })
    
    await act(async () => {
      vi.advanceTimersByTime(2000)
    })

    expect(api.getExecution).toHaveBeenCalledTimes(2)
    expect(callbacks.onComplete).toHaveBeenCalledWith(expect.objectContaining({ status: 'PARTIAL' }))

    // Fast forward to ensure polling stopped
    await act(async () => {
      vi.advanceTimersByTime(4000)
    })
    expect(api.getExecution).toHaveBeenCalledTimes(2) // No more calls

    unsubscribe()
    vi.useRealTimers()
  })
})
