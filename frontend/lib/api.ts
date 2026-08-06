import type { AuditResult } from "@/types/audit";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

/**
 * Calls the backend `POST /audit` endpoint.
 *
 * The backend does not perform real analysis yet -- it validates the URL
 * and returns a placeholder `AuditResult`. This client is written against
 * the real contract now so no rework is needed once analysis logic lands.
 */
export async function requestAudit(url: string): Promise<AuditResult> {
  const response = await fetch(`${API_BASE_URL}/audit`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new ApiError(
      detail || `Request failed with status ${response.status}`,
      response.status
    );
  }

  return response.json() as Promise<AuditResult>;
}
