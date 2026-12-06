import type {
  AnvilActRequest,
  AnvilActResponse,
  CaseDetailResponse,
  InterceptRequest,
  InterceptResponse,
  NetworkName,
  PackageEvidenceRequest,
  PackageEvidenceResponse,
  StatusResponse,
  VaultsResponse,
  VerifyEvidenceRequest,
  VerifyEvidenceResponse,
} from "./types";

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, message: string, detail?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  const text = await response.text();
  let parsed: unknown = null;
  if (text) {
    try {
      parsed = JSON.parse(text);
    } catch {
      parsed = { error: text };
    }
  }

  if (!response.ok) {
    const errObj = (parsed ?? {}) as { error?: string; detail?: unknown };
    const message =
      typeof errObj.error === "string" && errObj.error.trim()
        ? errObj.error
        : `Request failed with HTTP ${response.status}`;
    throw new ApiError(response.status, message, errObj.detail);
  }

  return parsed as T;
}

export function fetchStatus(network: NetworkName, rpcUrl?: string): Promise<StatusResponse> {
  const params = new URLSearchParams({ network });
  if (rpcUrl?.trim()) {
    params.set("rpc_url", rpcUrl.trim());
  }
  return requestJson<StatusResponse>(`/api/status?${params.toString()}`);
}

export function fetchVaults(network: NetworkName, rpcUrl?: string): Promise<VaultsResponse> {
  const params = new URLSearchParams({ network });
  if (rpcUrl?.trim()) {
    params.set("rpc_url", rpcUrl.trim());
  }
  return requestJson<VaultsResponse>(`/api/vaults?${params.toString()}`);
}

export function interceptTransaction(payload: InterceptRequest): Promise<InterceptResponse> {
  return requestJson<InterceptResponse>("/api/firewall/intercept", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function packageEvidence(
  payload: PackageEvidenceRequest,
): Promise<PackageEvidenceResponse> {
  return requestJson<PackageEvidenceResponse>("/api/evidence/package", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function verifyEvidence(
  payload: VerifyEvidenceRequest,
): Promise<VerifyEvidenceResponse> {
  return requestJson<VerifyEvidenceResponse>("/api/evidence/verify", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function anvilAct(payload: AnvilActRequest): Promise<AnvilActResponse> {
  return requestJson<AnvilActResponse>("/api/anvil/act", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchCaseDetail(
  caseId: string,
  network: NetworkName,
  rpcUrl?: string,
): Promise<CaseDetailResponse> {
  const params = new URLSearchParams({ network });
  if (rpcUrl?.trim()) {
    params.set("rpc_url", rpcUrl.trim());
  }
  return requestJson<CaseDetailResponse>(
    `/api/cases/${encodeURIComponent(caseId)}?${params.toString()}`,
  );
}
