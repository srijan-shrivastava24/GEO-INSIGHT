/**
 * Types mirroring `backend/app/models/audit.py`.
 *
 * Kept in sync by hand for now. If the API grows (OpenAPI codegen, tRPC,
 * etc.) this file becomes the natural place to generate into.
 */

export type AuditStatus = "received" | "not_implemented";

export interface AuditRequest {
  url: string;
}

export interface AuditResult {
  audit_id: string;
  url: string;
  status: AuditStatus;
  message: string;
}
