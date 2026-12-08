export function subscribeToExecution(executionId, callbacks) {
  const token = localStorage.getItem('token')
  let eventSource = null
  let pollInterval = null
  let isTerminal = false

  const stopPolling = () => {
    if (pollInterval) {
      clearInterval(pollInterval)
      pollInterval = null
    }
  }

  const handleTerminal = (status, finalData) => {
    if (isTerminal) return
    isTerminal = true
    if (eventSource) eventSource.close()
    stopPolling()
    callbacks.onComplete?.({ status, ...finalData })
  }

  const startPolling = async () => {
    stopPolling()
    const { getExecution } = await import('../api/workspace')
    pollInterval = setInterval(async () => {
      try {
        const data = await getExecution(executionId)
        callbacks.onEvent?.(data)
        if (['COMPLETED', 'FAILED', 'PARTIAL'].includes(data.status)) {
          handleTerminal(data.status, data)
        }
      } catch (err) {
        console.error('Polling error', err)
      }
    }, 2000) // Poll every 2 seconds
  }

  try {
    const apiBase = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')
    eventSource = new EventSource(
      `${apiBase}/api/v1/executions/${executionId}/events?token=${token}`
    )

    eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        callbacks.onEvent?.(data)

        if (['COMPLETED', 'FAILED', 'PARTIAL'].includes(data.status)) {
          handleTerminal(data.status, data)
        }
      } catch (e) {
        console.error('SSE Parse error', e)
      }
    }

    eventSource.onerror = (err) => {
      console.warn('SSE Error, falling back to polling...', err)
      if (eventSource) eventSource.close()
      eventSource = null
      callbacks.onError?.(err)
      if (!isTerminal) {
        startPolling()
      }
    }
  } catch (e) {
    console.warn('EventSource initialization failed, starting polling', e)
    startPolling()
  }

  return () => {
    isTerminal = true
    if (eventSource) eventSource.close()
    stopPolling()
  }
}
