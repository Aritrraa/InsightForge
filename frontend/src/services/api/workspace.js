import api from '../../utils/api'

export const getInvestigations = async () => {
  const { data } = await api.get('/api/v1/investigations')
  return data
}

export const createInvestigation = async (title) => {
  const { data } = await api.post('/api/v1/investigations', { title })
  return data
}

export const getInvestigation = async (id) => {
  const { data } = await api.get(`/api/v1/investigations/${id}`)
  return data
}

export const listInvestigationExecutions = async (id) => {
  const { data } = await api.get(`/api/v1/investigations/${id}/executions`)
  return data
}

export const attachSource = async (investigationId, sourceId) => {
  const { data } = await api.post(`/api/v1/investigations/${investigationId}/sources`, { source_id: sourceId })
  return data
}

export const submitQuery = async (investigationId, query, idempotencyKey) => {
  const { data } = await api.post(`/api/v1/investigations/${investigationId}/queries`, {
    query,
    provider: 'groq',
    idempotency_key: idempotencyKey
  })
  return data
}

export const getExecution = async (executionId) => {
  const { data } = await api.get(`/api/v1/executions/${executionId}`)
  return data
}

export const getExecutionSteps = async (executionId) => {
  const { data } = await api.get(`/api/v1/executions/${executionId}/steps`)
  return data
}

export const getExecutionToolRuns = async (executionId) => {
  const { data } = await api.get(`/api/v1/executions/${executionId}/tool_runs`)
  return data
}

export const getEvidence = async (investigationId) => {
  const { data } = await api.get(`/api/v1/investigations/${investigationId}/evidence`)
  return data
}

export const getFindings = async (investigationId) => {
  const { data } = await api.get(`/api/v1/investigations/${investigationId}/findings`)
  return data
}

export const retryExecution = async (executionId) => {
  const { data } = await api.post(`/api/v1/executions/${executionId}/retry`)
  return data
}

export const generateReport = async (investigationId, payload) => {
  const { data } = await api.post(`/api/v1/investigations/${investigationId}/reports`, payload)
  return data
}

export const getReports = async (investigationId) => {
  const { data } = await api.get(`/api/v1/investigations/${investigationId}/reports`)
  return data
}

export const getReportDownloadUrl = (reportId) => {
  return `/api/v1/reports/${reportId}/download`
}
