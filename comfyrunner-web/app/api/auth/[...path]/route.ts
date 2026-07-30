import { NextRequest, NextResponse } from 'next/server'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8001'

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ path: string[] }> }
) {
  const resolvedParams = await params
  return handleRequest(request, resolvedParams.path, 'GET')
}

export async function POST(
  request: NextRequest,
  { params }: { params: Promise<{ path: string[] }> }
) {
  const resolvedParams = await params
  return handleRequest(request, resolvedParams.path, 'POST')
}

export async function DELETE(
  request: NextRequest,
  { params }: { params: Promise<{ path: string[] }> }
) {
  const resolvedParams = await params
  return handleRequest(request, resolvedParams.path, 'DELETE')
}

async function handleRequest(
  request: NextRequest,
  pathSegments: string[],
  method: string
) {
  try {
    const path = pathSegments.join('/')
    const url = new URL(request.url)
    const searchParams = url.searchParams.toString()
    const apiUrl = `${API_BASE_URL}/auth/${path}${searchParams ? `?${searchParams}` : ''}`

    // Get request body for POST and DELETE requests
    let body: string | undefined
    if (method === 'POST' || method === 'DELETE') {
      try {
        body = await request.text()
      } catch (e) {
        // No body
      }
    }

    // Forward headers (excluding host and connection headers)
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
    }
    
    // Get auth token from Authorization header or from request body/cookies if needed
    const authHeader = request.headers.get('authorization')
    if (authHeader) {
      headers['Authorization'] = authHeader
    } else {
      // Try to get token from cookie or other sources if needed
      // For now, we'll rely on the Authorization header
    }

    const response = await fetch(apiUrl, {
      method,
      headers,
      body: body || undefined,
    })

    // Get response data
    const contentType = response.headers.get('content-type')
    let data: any
    
    if (contentType?.includes('application/json')) {
      data = await response.json().catch(() => ({}))
    } else {
      const text = await response.text().catch(() => '')
      try {
        data = JSON.parse(text)
      } catch {
        data = { detail: text || 'Request failed' }
      }
    }

    const status = response.status

    // Return response with same status code
    return NextResponse.json(data, { status })
  } catch (error) {
    console.error('API proxy error:', error)
    return NextResponse.json(
      { detail: error instanceof Error ? error.message : 'Internal server error' },
      { status: 500 }
    )
  }
}
