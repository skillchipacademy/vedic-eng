export interface HealthResponse {
  status: 'ok'
  service: string
  version: string
  api_version: string
  environment: string
  timestamp: string
}

export interface ApiErrorDetail {
  field?: string
  message: string
  option?: string
  utc_offset?: string
}

export interface ApiErrorBody {
  error: {
    code: string
    message: string
    details?: ApiErrorDetail[]
  }
}
