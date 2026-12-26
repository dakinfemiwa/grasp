// Thin client for the Grasp FastAPI backend. All backend calls go through apiFetch.

const apiUrl = (
  process.env.NEXT_PUBLIC_API_URL ?? "/api-proxy"
).replace(/\/$/, "");

/** Mirrors the backend's {"error": {"code", "message", "details"?}} shape. */
export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
    public readonly details?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type ApiFetchOptions = Omit<RequestInit, "body"> & {
  /** Clerk session token, sent as a Bearer token. */
  token?: string | null;
  body?: unknown;
};

export async function apiFetch<T>(
  path: string,
  { token, body, headers, ...init }: ApiFetchOptions = {},
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${apiUrl}/api/v1${path}`, {
      cache: "no-store",
      ...init,
      headers: {
        ...(body !== undefined && { "Content-Type": "application/json" }),
        ...(token && { Authorization: `Bearer ${token}` }),
        ...headers,
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError(0, "NETWORK_ERROR", "The Grasp API is unreachable.");
  }

  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    const error = payload?.error;
    throw new ApiError(
      response.status,
      error?.code ?? "HTTP_ERROR",
      error?.message ?? `Request failed with status ${response.status}.`,
      error?.details,
    );
  }

  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export type HealthResponse = {
  status: string;
  service: string;
  database: string;
};

export function getHealth(): Promise<HealthResponse> {
  return apiFetch<HealthResponse>("/health");
}

// --- Practice API (all require a Clerk session token) ------------------------------

export type ReviewStatus = "draft" | "reviewed" | "approved";
export type StepOutcome = "correct" | "incorrect" | "missing";
export type EvidenceOutcome = "correct" | "partial" | "incorrect";
export type FieldKind =
  | "choice"
  | "expression"
  | "equation"
  | "number"
  | "number_list";

export type Objective = {
  id: string;
  title: string;
  description: string;
  domain_area: string;
  success_criteria: string[];
  prerequisites: string[];
  domains: string[];
  evidence_types: string[];
  spec_refs: string[];
  catalogue_version: number;
};

export type ScenarioSummary = {
  id: string;
  version: number;
  title: string;
  presentation: string;
  review_status: ReviewStatus;
};

export type TemplateSummary = {
  id: string;
  version: number;
  title: string;
  domain: string;
  primary_objective: string;
  secondary_objectives: string[];
  spec_refs: string[];
  review_status: ReviewStatus;
  scenarios: ScenarioSummary[];
};

export type ResponseField = {
  name: string;
  label: string;
  kind: FieldKind;
  help: string;
  options: string[];
  unit: string | null;
};

/** A curve to draw. `table` holds its whole-number points, for anyone who cannot use the picture. */
export type Graph = {
  label: string;
  x_range: [number, number];
  y_range: [number, number];
  curve: [number, number][];
  table: [number, number][];
};

export type QuestionInstance = {
  id: number;
  template_id: string;
  template_version: number;
  scenario: ScenarioSummary;
  prompt: string;
  figures: Graph[];
  difficulty: number;
  objectives: { id: string; is_primary: boolean }[];
  response_fields: ResponseField[];
  hints: { id: string; objective: string; text: string }[];
};

export type StructuredResponse = Record<string, string | number | number[]>;

export type AttemptResult = {
  evidence_id: number;
  attempt_number: number;
  outcome: EvidenceOutcome;
  steps: {
    step: string;
    objective: string;
    outcome: StepOutcome;
    feedback: string;
  }[];
  objective_outcomes: Record<string, StepOutcome>;
  expected_answer: Record<string, unknown>;
  worked_solution: { objective: string; title: string; text: string }[];
};

export type EvidenceSummary = {
  note: string;
  total_attempts: number;
  objectives: {
    id: string;
    title: string;
    correct: number;
    incorrect: number;
    missing: number;
    last_outcome: StepOutcome | null;
    last_at: string | null;
  }[];
  recent: {
    evidence_id: number;
    instance_id: number;
    template_id: string;
    template_title: string;
    scenario_title: string;
    attempt_number: number;
    outcome: EvidenceOutcome;
    created_at: string;
  }[];
};

export const practiceApi = {
  objectives: (token: string | null) =>
    apiFetch<Objective[]>("/objectives", { token }),
  templates: (token: string | null) =>
    apiFetch<TemplateSummary[]>("/templates", { token }),
  createInstance: (
    token: string | null,
    body: {
      template_id?: string;
      topic?: string;
      mix?: string[];
      scenario_id?: string;
      avoid_template_id?: string;
      seed?: number;
    },
  ) =>
    apiFetch<QuestionInstance>("/practice/instances", {
      method: "POST",
      token,
      body,
    }),
  submitAttempt: (
    token: string | null,
    instanceId: number,
    body: {
      response: StructuredResponse;
      hints_used: string[];
      time_taken_ms?: number;
      mode?: "topic" | "mixed";
    },
  ) =>
    apiFetch<AttemptResult>(`/practice/instances/${instanceId}/attempts`, {
      method: "POST",
      token,
      body,
    }),
  evidenceSummary: (token: string | null) =>
    apiFetch<EvidenceSummary>("/practice/evidence/summary", { token }),
};

// --- Workings (step-by-step solutions); mirrors apps/api/app/schemas/workings.py -------------

export type VerificationStatus = "VERIFIED" | "DISPROVED" | "UNVERIFIED" | "EXECUTION_ERROR" | "TIMEOUT";

export const OPERATIONS = [
  { id: "algebra.add_both", label: "Add to both sides", number: true },
  { id: "algebra.subtract_both", label: "Subtract from both sides", number: true },
  { id: "algebra.multiply_both", label: "Multiply both sides", number: true },
  { id: "algebra.divide_both", label: "Divide both sides", number: true },
  { id: "algebra.expand_brackets", label: "Expand brackets", number: false },
  { id: "algebra.simplify", label: "Simplify", number: false },
] as const;

export type OperationId = (typeof OPERATIONS)[number]["id"];

export interface WorkingsStep {
  sequence: number;
  client_step_id: string;
  expression: string;
  claimed_reason: string | null;
  interpretation_status: "matched" | "ambiguous" | "unknown";
  candidate_operations: { rule_id: string; label: string; argument: string | null }[];
  claimed_reason_status: "consistent" | "inconsistent" | "unrecognised" | "not_given";
  verification_status: VerificationStatus;
  verified_by: string;
  kernel_checked: boolean;
  consistent_with_original: "yes" | "no" | "unknown";
  goal_reached: boolean;
  mathematical_feedback: string;
  next_action: "continue" | "revise_step" | "done" | "retry_later";
  help_available: boolean;
}

export interface WorkingsHelp {
  hint: string;
  worked_example: string[];
  contrast: { valid: string; invalid: string; why: string };
  transfer_family: string;
}

export interface WorkingsCriterion {
  id: string;
  description: string;
  marks: number;
  state: "awarded" | "not_awarded" | "pending";
  evidence_steps: number[];
  basis: string;
}

export interface WorkingsResult {
  rubric_id: string;
  rubric_version: number;
  marks_awarded: number;
  marks_available: number;
  criteria: WorkingsCriterion[];
  correctness: "correct" | "not_solved" | "unresolved";
  completeness: "working_shown" | "answer_only" | "none";
  unresolved_steps: number[];
  ambiguous_steps: number[];
  locally_valid_after_error: number[];
  claimed_method_mismatches: number[];
  strategy_notes: string[];
  note: string;
}

export interface WorkingsAttempt {
  id: number;
  family_id: string;
  family_version: number;
  prompt: string;
  start_equation: string;
  kind: "equation" | "expand";
  status: "in_progress" | "finished";
  steps: WorkingsStep[];
  result: WorkingsResult | null;
  help_available: boolean;
}

export const workingsApi = {
  start: (token: string | null, question: { family_id?: string; seed?: number } = {}) =>
    apiFetch<WorkingsAttempt>("/workings/attempts", { method: "POST", token, body: question }),
  get: (token: string | null, id: number) =>
    apiFetch<WorkingsAttempt>(`/workings/attempts/${id}`, { token }),
  submitStep: (
    token: string | null,
    id: number,
    body: {
      client_step_id: string;
      sequence: number;
      expression: string;
      claimed_reason?: string;
      claimed_operation?: { rule_id: OperationId; argument?: string };
    },
  ) =>
    apiFetch<WorkingsStep>(`/workings/attempts/${id}/steps`, {
      method: "POST",
      token,
      body: {
        client_step_id: body.client_step_id,
        sequence: body.sequence,
        workings: { format: "math", expression: body.expression },
        ...(body.claimed_reason ? { claimed_reason: body.claimed_reason } : {}),
        ...(body.claimed_operation ? { claimed_operation: body.claimed_operation } : {}),
      },
    }),
  help: (token: string | null, id: number) =>
    apiFetch<WorkingsHelp>(`/workings/attempts/${id}/help`, { method: "POST", token }),
  finish: (token: string | null, id: number) =>
    apiFetch<WorkingsResult>(`/workings/attempts/${id}/finish`, { method: "POST", token }),
};

// --- Diagnosis; mirrors apps/api/app/schemas/diagnosis.py -------------------------------------

export interface NextQuestion {
  family_id: string;
  seed: number;
  title: string;
  reason_label: string;
}

export interface KnowledgeSummary {
  enabled: boolean;
  skills: {
    id: string;
    title: string;
    status: "not_enough_evidence" | "developing" | "secure";
    evidence_count: number;
  }[];
  worth_checking: { id: string; title: string }[];
  note: string;
}

export interface Settings {
  adaptive_enabled: boolean;
  adaptive_changed_at: string | null;
  level_focus: LevelFocus;
}

export const settingsApi = {
  get: (token: string | null) => apiFetch<Settings>("/me/settings", { token }),
  update: (token: string | null, body: { adaptive_enabled?: boolean; level_focus?: LevelFocus }) =>
    apiFetch<Settings>("/me/settings", { method: "PUT", token, body }),
};

export type TopicLevel = "gcse" | "gcse_higher" | "a_level";
export type LevelFocus = "all" | "gcse" | "a_level";

export interface TopicProgress {
  levels: TopicLevel[];
  slug: string;
  title: string;
  description: string;
  kind: "workings" | "model";
  sources: string[];
  questions: number;
  last_at: string | null;
  confidence: "not_enough" | "developing" | "secure" | null;
}

export interface Overview {
  adaptive_enabled: boolean;
  level_focus: LevelFocus;
  topics: TopicProgress[];
  recent: string[];
}

export interface Agreement {
  required: boolean;
  age_required: boolean;
  version: string;
}

export const agreementApi = {
  get: (token: string | null) => apiFetch<Agreement>("/me/agreement", { token }),
  agree: (token: string | null, body: { date_of_birth?: string; accept_terms: boolean; privacy_read: boolean }) =>
    apiFetch<Agreement>("/me/agreement", { method: "POST", token, body }),
};

export const accountApi = {
  export: (token: string | null) => apiFetch<Record<string, unknown>>("/me/export", { token }),
  remove: (token: string | null) => apiFetch<void>("/me", { method: "DELETE", token, body: { confirm: "delete" } }),
};

export const topicsApi = {
  overview: (token: string | null) => apiFetch<Overview>("/students/me/overview", { token }),
};

export const diagnosisApi = {
  next: (token: string | null) => apiFetch<NextQuestion>("/diagnosis/next", { method: "POST", token }),
  knowledge: (token: string | null) => apiFetch<KnowledgeSummary>("/students/me/knowledge", { token }),
};

/** Human-readable text for an ApiError, including 422 field details. */
export function describeApiError(error: unknown): string {
  if (!(error instanceof ApiError)) return "Something went wrong.";
  if (error.code === "VALIDATION_ERROR" && Array.isArray(error.details)) {
    return (error.details as { loc: (string | number)[]; message: string }[])
      .map((d) => `${d.loc.slice(2).join(".") || d.loc.join(".")}: ${d.message}`)
      .join("; ");
  }
  return error.message;
}
