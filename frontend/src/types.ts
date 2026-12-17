// Mirrors the subset of backend models (backend/accesspath/models.py) the UI reads.

export interface TaskStep {
  action: string;
  target: string;
  value?: string | null;
  milestone?: string | null;
  context?: string | null;
  effect?: Record<string, string> | null;
}

export interface Scenario {
  id: string;
  title: string;
  workflow: string;
  objective: string;
  variants: string[];
  steps: TaskStep[];
  completion: Record<string, unknown>;
  url: Record<string, string>;
}

export interface Rect { x: number; y: number; w: number; h: number }

export interface Frame {
  t: number;
  step_index: number | null;
  file: string;
  caption: string;
  focus_rect?: Rect | null;
  focus_label?: string | null;
  url: string;
}

export interface SweepRecord {
  direction: string;
  outcome: string;
  stops: string[];
  stop_labels: string[];
  includes_body: boolean;
  presses: number;
}

export interface StepResult {
  index: number;
  step: TaskStep;
  status: 'ok' | 'failed' | 'skipped';
  failure_kind?: string | null;
  message: string;
  key_presses: number;
  actions: number;
  attempts: number;
  notes: string[];
  sweeps: SweepRecord[];
  milestone_verified?: boolean | null;
  started_t: number;
  ended_t: number;
}

export interface ActionRecord {
  seq: number;
  t: number;
  action: Record<string, unknown>;
  allowed: boolean;
  denied_reason?: string | null;
  step_index?: number | null;
  focus_label?: string | null;
}

export interface RunTrace {
  run_id: string;
  mode: 'standard' | 'keyboard';
  status: string;
  status_reason: string;
  duration_s: number;
  steps: StepResult[];
  actions: ActionRecord[];
  denials: ActionRecord[];
  frames: Frame[];
  blocked_requests: string[];
  page_errors: string[];
  verification?: { verified: boolean | null; message: string; checks: Record<string, unknown>[] } | null;
}

export interface WcagRef { sc: string; name: string; level: string; url: string }

export interface Finding {
  id: string;
  kind: string;
  title: string;
  severity: string;
  confidence: string;
  blocking: boolean;
  step_index?: number | null;
  milestone?: string | null;
  element?: Record<string, unknown> | null;
  expected: string;
  observed: string;
  reproduction: string[];
  evidence: Record<string, unknown>[];
  wcag: WcagRef[];
  remediation: string;
  remediation_source: string;
  source: string;
  related_axe: { rule: string; impact?: string; help?: string; helpUrl?: string }[];
}

export interface MilestoneRow {
  index: number;
  label: string;
  standard: string;
  keyboard: string;
  standard_verified?: boolean | null;
  keyboard_verified?: boolean | null;
}

export interface Report {
  run_id: string;
  verdict: string;
  verdict_reason: string;
  execution_mode: string;
  variant?: string | null;
  scenario_id?: string | null;
  task: { id: string; title: string; objective: string; start_url: string; steps: TaskStep[] };
  standard: RunTrace;
  keyboard: RunTrace;
  milestones: MilestoneRow[];
  first_divergence?: Record<string, unknown> | null;
  findings: Finding[];
  axe_summary: { states_scanned?: number; rules?: { rule: string; impact?: string; help?: string; helpUrl?: string; states: string[]; nodes: number }[] };
  metrics: Record<string, number>;
}

export interface RunRecord {
  id: string;
  kind: string;
  parent_id?: string | null;
  scenario_id?: string | null;
  variant?: string | null;
  execution_mode: string;
  status: string;
  verdict?: string | null;
  error?: string | null;
  created_at: number;
  finished_at?: number | null;
  task: { id: string; title: string; objective: string; start_url: string; steps: TaskStep[] };
  report?: Report | null;
  extra?: { comparison?: Comparison; plan?: Record<string, unknown> };
}

export interface RunSummary {
  id: string;
  kind: string;
  scenario_id?: string | null;
  variant?: string | null;
  status: string;
  verdict?: string | null;
  title?: string;
  created_at: number;
  execution_mode: string;
  parent_id?: string | null;
}

export interface Comparison {
  original: { run_id: string; verdict: string; variant?: string | null; standard: string; keyboard: string };
  reproduction: { run_id: string; verdict: string; variant?: string | null; standard: string; keyboard: string } | null;
  repaired: { run_id: string; verdict: string; variant?: string | null; standard: string; keyboard: string };
  barrier_reproduced: boolean | null;
  barrier_resolved: boolean;
  regressions: { mode: string; milestone: string; before: string; after: string; message: string }[];
  new_barriers: { kind: string; milestone: string; title: string }[];
  new_non_blocking_issues: { kind: string; title: string }[];
  resolved_non_blocking_issues: string[];
  verified_fix: boolean;
  summary: string;
}

export interface LiveEvent {
  seq: number;
  t: number;
  kind: string;
  data: Record<string, unknown>;
}

// ---------------------------------------------------------------- explorations (Phase 2)

export interface GraphState {
  id: string;
  url: string;
  path: string;
  title: string;
  depth: number;
  parent: string | null;
  reveal_fp: string | null;
  reveal_label: string | null;
  observation: string;
  tab_stops: number;
  tab_outcome: string;
  keyboard_reached: boolean | null;
  pointer_reached: boolean | null;
  forms?: number;
  headings?: string[];
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  target_url?: string | null;
  kind: 'navigate' | 'reveal';
  label: string;
  role?: string;
  control_fp?: string;
  pointer_ok: boolean;
  keyboard_reachable: boolean | null;
  keyboard_ok: boolean | null;
  note: string;
}

export interface Graph {
  start_url: string;
  states: GraphState[];
  edges: GraphEdge[];
  workflows: { id: string; name: string; state: string; verdict: string; run_id?: string }[];
  truncated: boolean;
  stats: Record<string, any>;
}

export interface WorkflowDef {
  id: string;
  name: string;
  goal: string;
  state: string;
  start_url: string;
  steps: TaskStep[];
}

export interface RepairAttempt {
  attempt: number;
  rationale?: string;
  source_patch?: string;
  spec?: { transform: string; selector: string; params: Record<string, unknown> };
  specs?: { transform: string; selector: string; params: Record<string, unknown> }[];
  run_id?: string;
  verdict?: string;
  verdict_reason?: string;
  error?: string;
  comparison?: { verified_fix: boolean; summary?: string; regressions?: unknown[] };
  regression_sweep?: { workflow: string; verdict: string; regressed: boolean; run_id?: string; reused?: boolean; not_attributable?: string; verified_by?: string }[];
  verified?: boolean;
  sweep_caveats?: { swept: number; not_attributable: number; passed_on_second_run: number };
  sweep_inconclusive?: string;
  // A keyboard-graph finding's repair: the probe that found the barrier, run again with the overlay.
  probe?: { passed: boolean; pointer_same?: boolean; pointer?: string; keyboard_reachable?: boolean | null;
    keyboard_ok?: boolean | null; note?: string; tab_stops?: { ok: boolean; added?: number; problems?: number; note?: string } };
}

export interface WorkflowResult {
  workflow: WorkflowDef;
  original_workflow?: WorkflowDef | null;
  run_id: string;
  attempts: { run_id: string; kind: string; verdict: string; reason: string }[];
  verdict: string;
  verdict_reason: string;
  confirmed: boolean;
  investigation: { diagnosis: string; rationale: string; revised: boolean; error?: string } | null;
  rehearsal?: Rehearsal | null;
  standard_completed: boolean;
  keyboard_completed: boolean;
  failed_step: number | null;
  findings: { id: string; kind: string; title: string; blocking: boolean; severity: string; element?: string; wcag?: string[] }[];
  metrics: Record<string, number | null>;
  alternative?: Record<string, any> | null;
  alternative_search?: Record<string, any> | null;
  repair?: { verified: boolean; attempts?: RepairAttempt[]; before_run_id?: string; after_run_id?: string; spec?: any; source_patch?: string;
    transform_description?: string; method?: string; skipped?: string; check?: string; page_scope?: string } | null;
  regression_test?: { filename: string; kind: string; selector: string; code: string } | null;
  source_repair?: { available: boolean; verified: boolean; attempts: SourceRepairAttempt[]; file?: string; diff?: string;
    after_run_id?: string; reason?: string; method?: string } | null;
}

export interface CostSummary {
  calls: number;
  cached_calls: number;
  failed_calls: number;
  input_tokens: number;
  output_tokens: number;
  cost_usd: number;
  models: string[];
  by_purpose: Record<string, { calls: number; cached: number; input_tokens: number; output_tokens: number; cost_usd: number; failed: number }>;
  max_usd: number | null;
}

export interface ExplorationResult {
  graph?: Graph;
  workflows?: WorkflowResult[];
  workflows_discovered?: number;
  rejected_proposals?: string[];
  impact?: Record<string, any>;
  cost?: CostSummary;
  llm_calls?: Record<string, any>[];
  duration_s?: number;
  summary?: Record<string, any>;
  phase?: string;
  coverage?: Coverage;
  journey?: Journey;
}

export type JourneyStatus = 'works' | 'blocked' | 'blocked_upstream' | 'broken' | 'unknown';

export interface JourneyFix {
  verified: boolean;
  summary?: string;
  overlay?: { rationale?: string | null; suggested_source_change?: string | null; transforms?: string[]; run_id?: string | null };
  source?: { diff?: string | null; file?: string | null };
}

export interface JourneyNode {
  id: string;
  kind: 'page' | 'task';
  name: string;
  path: string;
  state: string;
  parent: string | null;
  status: JourneyStatus;
  reason: string;
  runs: (string | null)[];
  workflow_id: string | null;
  fix: JourneyFix | null;
  finding?: { title?: string; wcag?: string[]; element?: string | null } | null;
  alternative?: { name?: string | null; keyboard_completed?: boolean; outcome_preserved?: boolean } | null;
  /** Known ways into a page, and whether a keyboard user can follow each one. */
  routes?: { from: string; from_name: string; label: string; keyboard: boolean }[];
}

export interface Journey {
  nodes: JourneyNode[];
  edges: { source: string; target: string; tree: boolean; keyboard?: boolean | null }[];
  summary: Partial<Record<JourneyStatus, number>>;
  lines: string[];
}

export interface Coverage {
  workflows: { id: string; name: string; state: string; status: string; confidence: string; reason: string }[];
  workflow_status_counts: Record<string, number>;
  confirmed_barriers: number;
  budget?: { states?: number; state_ceiling?: number; crawl_s?: number | null; crawl_ceiling_s?: number; workflow_ceiling?: number;
             cost_usd?: number; cost_ceiling_usd?: number; ceilings_hit?: string[] };
  keyboard_unreachable: { state: string; path?: string; reveal?: string | null; evidence: string }[];
  untested_task_states: { state: string; path?: string; why: string }[];
  untested_pointer_only_controls: { state: string; label: string; note: string }[];
  unexplored_branches: number;
  unexplored_by_reason: Record<string, number>;
  candidates?: number | null;
  candidates_probed?: number | null;
  probed_ratio?: number | null;
  crawl: string;
  note: string;
}

export interface SourceRepairAttempt {
  attempt: number;
  edits?: Record<string, string>[];
  rationale?: string;
  diff?: string;
  error?: string;
  verdict?: string;
  verdict_reason?: string;
  run_id?: string;
  verified?: boolean;
  regression_sweep?: { workflow: string; run_id: string; verdict: string; regressed: boolean }[];
}

export interface ExplorationRecord {
  id: string;
  start_url: string;
  status: string;
  phase: string | null;
  error: string | null;
  created_at: number;
  finished_at: number | null;
  options?: Record<string, unknown>;
  result?: ExplorationResult | null;
  summary?: Record<string, any> | null;
  runs?: RunSummary[];
}

/** Phase 4: the AI operator's live rehearsal of a task (how the AI did it), before both agents replay the plan. */
export interface RehearsalTurn {
  n: number;
  thought: string;
  tool: string;
  args: Record<string, string | number>;
  status: string;
  effect: string;
  message: string;
}

export interface Rehearsal {
  completed: boolean;
  reason: string;
  calls: number;
  actions: number;
  minimised?: boolean;
  turns: RehearsalTurn[];
  plan: { action: string; target: string; value?: string; context?: string }[];
}
