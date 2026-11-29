/**
 * Zod schemas for the AutoMind chat protocol v2 (specs/002-conversational-mvp/contracts/chat-protocol.md),
 * backward-compatible with the demo protocol v1 (docs/demo-protocol.md).
 * Every incoming WebSocket / REST payload is validated here. Unknown block
 * types and unknown server message types are ignored (forward compatibility).
 */
import { z } from "zod";

export const ProvenanceSchema = z.enum([
  "MANUFACTURER_CLAIM",
  "MEASURED",
  "SOURCED_FACT",
  "DERIVED",
  "SIMULATED_ESTIMATE",
  "ASSUMPTION",
]);
export type Provenance = z.infer<typeof ProvenanceSchema>;

export const ConfidenceSchema = z.enum(["HIGH", "MEDIUM", "LOW"]);
export type Confidence = z.infer<typeof ConfidenceSchema>;

export const SourceRefSchema = z.object({
  name: z.string(),
  url: z.string(),
  type: z.enum([
    "MANUFACTURER",
    "INSTRUMENTED_TEST",
    "PUBLICATION",
    "ENCYCLOPEDIA",
    "SPEC_DATABASE",
  ]),
  retrieved_at: z.string(),
  excerpt: z.string().nullish(),
  // spec 003 (FR-012): favourite source, values read from the site's table, or rejected for another variant
  favourite: z.boolean().nullish(),
  extracted_by: z.enum(["READER", "LLM"]).nullish(),
  // spec 011 FR-022 (010 T059): read from a registry candidate; it counts as half an independent source
  unverified: z.boolean().nullish(),
  rejected: z
    .object({ reason: z.string(), other: z.string().nullish() })
    .nullish(),
});
export type SourceRef = z.infer<typeof SourceRefSchema>;

export const CarSchema = z.object({
  id: z.string(),
  label: z.string(),
  powertrain: z.enum(["ICE", "BEV", "HEV", "PHEV", "MHEV"]),
  from_cache: z.boolean(),
  researched_at: z.string(),
});
export type Car = z.infer<typeof CarSchema>;

const SpecValueSchema = z.object({
  car_id: z.string(),
  available: z.boolean(),
  display: z.string().nullable(),
  value: z.union([z.number(), z.string()]).nullable(),
  provenance: ProvenanceSchema.nullable(),
  confidence: ConfidenceSchema.nullable(),
  sources: z.array(SourceRefSchema),
  missing: z.boolean().nullish(), // spec 004 FR-016
  better: z.boolean().nullish(), // the clearly best car of a meaningful difference
});
export type SpecValue = z.infer<typeof SpecValueSchema>;

export const SpecTableBlockSchema = z.object({
  type: z.literal("spec_table"),
  title: z.string(),
  cars: z.array(CarSchema),
  rows: z.array(
    z.object({
      key: z.string(),
      label: z.string(),
      unit: z.string().nullable(),
      values: z.array(SpecValueSchema),
      meaningful: z.boolean().nullish(),
    }),
  ),
});

export const MetricBarsBlockSchema = z.object({
  type: z.literal("metric_bars"),
  title: z.string(),
  metrics: z.array(
    z.object({
      key: z.string(),
      label: z.string(),
      unit: z.string(),
      better: z.enum(["higher", "lower"]),
      values: z.array(
        z.object({
          car_id: z.string(),
          label: z.string(),
          value: z.number().nullable(),
        }),
      ),
    }),
  ),
});

export const RaceChartBlockSchema = z.object({
  type: z.literal("race_chart"),
  title: z.string(),
  prediction: z.string().nullish(),
  prediction_correct: z.boolean().nullish(),
  model_version: z.string(),
  settings: z.object({
    surface: z.enum(["DRY", "WET"]),
    extra_load_kg: z.number(),
    temperature_c: z.number(),
    altitude_m: z.number(),
  }),
  series: z.array(
    z.object({
      car_id: z.string(),
      label: z.string(),
      t: z.array(z.number()),
      v_kmh: z.array(z.number()),
      s_m: z.array(z.number()),
    }),
  ),
  results: z.array(
    z.object({
      car_id: z.string(),
      label: z.string(),
      rank: z.number(),
      t_0_100: z.number(),
      t_0_200: z.number().nullable(),
      t_400m: z.number(),
      v_400m: z.number(),
      claimed_0_100: z.number().nullable(),
    }),
  ),
  excluded: z.array(
    z.object({ car_id: z.string(), label: z.string(), reason: z.string() }),
  ),
  assumptions: z.array(
    z.object({
      car_id: z.string(),
      items: z.array(
        z.object({
          name: z.string(),
          value: z.union([z.number(), z.string()]),
          unit: z.string().nullable(),
        }),
      ),
    }),
  ),
});

export const ProfileScoresBlockSchema = z.object({
  type: z.literal("profile_scores"),
  title: z.string(),
  profile: z.enum(["performance", "smart_buyer", "tech"]),
  criteria: z.array(
    z.object({ key: z.string(), label: z.string(), weight: z.number() }),
  ),
  scores: z.array(
    z.object({
      car_id: z.string(),
      label: z.string(),
      total: z.number(),
      parts: z.record(z.string(), z.number().nullable()),
    }),
  ),
  winner_car_id: z.string().nullable(),
});

export const MaintenanceBlockSchema = z.object({
  type: z.literal("maintenance"),
  title: z.string(),
  items: z.array(
    z.object({
      car_id: z.string(),
      label: z.string(),
      interval_km: z.number().nullable(),
      interval_months: z.number().nullable(),
      annual_cost_eur: z.number().nullable(),
      basis: z.enum(["SOURCED", "ASSUMPTION"]),
      notes: z.array(z.string()),
    }),
  ),
});

export const SourcesBlockSchema = z.object({
  type: z.literal("sources"),
  title: z.string(),
  items: z.array(SourceRefSchema),
});

export const NoticeBlockSchema = z.object({
  type: z.literal("notice"),
  level: z.enum(["info", "warning"]),
  text: z.string(),
});

export const BasisSchema = z.enum(["SOURCED", "ASSUMPTION"]);
export const PersonaSchema = z.enum([
  "EXPERT",
  "PERFORMANCE",
  "BUYER",
  "UNKNOWN",
]);
export type Persona = z.infer<typeof PersonaSchema>;
export const ConditionSchema = z.enum(["NEW", "USED", "UNKNOWN"]);

export const CaseSummaryBlockSchema = z.object({
  type: z.literal("case_summary"),
  persona: PersonaSchema,
  facts: z.array(z.string()),
  cars: z.array(
    z.object({
      key: z.string(),
      label: z.string(),
      condition: ConditionSchema,
      year: z.number().nullable(),
      // spec 010 FR-036: engine · gearbox · trim · year of the resolved version
      variant_label: z.string().nullish(),
      variant_id: z.string().nullish(),
    }),
  ),
});

// spec 010 FR-035: what was agreed after a confirmation (persisted, read-only)
export const AgreedBlockSchema = z.object({
  type: z.literal("agreed"),
  cars: z.array(
    z.object({
      key: z.string(),
      label: z.string(),
      variant_label: z.string().nullish(),
      basis: z.string().default("LOOKED_UP"),
      // a car not sold in Spain: where it was found ("… в Европе не продаётся — нашёл на рынке Китая")
      note: z.string().nullish(),
    }),
  ),
});

export const CriteriaScoresBlockSchema = z.object({
  type: z.literal("criteria_scores"),
  title: z.string(),
  criteria_version: z.number(),
  criteria: z.array(
    z.object({
      key: z.string(),
      label: z.string(),
      weight: z.number(),
      definition: z.string(),
      inputs: z.array(z.string()).nullish(), // the data the score is built from (criteria.yaml)
      delta: z.number().nullish(), // spec 007: change since the previous report
      reasons: z
        .array(z.object({ code: z.string(), points: z.number() }))
        .nullish(),
    }),
  ),
  cars: z.array(
    z.object({
      car_id: z.string(),
      label: z.string(),
      ranked: z.boolean(),
      total: z.number().nullable(),
      coverage: z.number(),
      delta: z.number().nullish(),
      parts: z.record(
        z.string(),
        z.object({
          score: z.number().nullable(),
          insufficient: z.boolean(),
          inputs: z.array(z.string()),
          delta: z.number().nullish(),
        }),
      ),
    }),
  ),
  winner_car_id: z.string().nullable(),
  unmapped_wishes: z.array(z.string()),
  compared_on: z.array(z.string()).nullish(), // criteria every car has data for (the ranking basis)
  relative: z.record(z.string(), z.record(z.string(), z.number())).nullish(), // spec 004: best car = 100
  not_compared: z.array(z.string()).nullish(), // criteria some car has no data for
  single: z.boolean().nullish(),
  tie: z.boolean().nullish(),
});

export const EnergyPartSchema = z.object({
  energy: z.string(),
  km: z.number(),
  per_100km: z.number(),
  unit: z.string(),
  price: z.number(),
  annual_eur: z.number(),
});

export const TcoBlockSchema = z.object({
  type: z.literal("tco"),
  title: z.string(),
  annual_km: z.number(),
  annual_km_assumed: z.boolean().nullish(), // chat 5821ac77: the user never said it
  years: z.number().default(5),
  cars: z.array(
    z.object({
      car_id: z.string(),
      label: z.string(),
      condition: z.enum(["NEW", "USED"]),
      age_years: z.number().nullable(),
      annual_total: z.number(),
      five_year_total: z.number(),
      depreciation_left_out: z.boolean().optional(), // spec 006: another car's value loss is unknown
      items: z.array(
        z.object({
          kind: z.enum([
            "MAINTENANCE",
            "ENERGY",
            "TYRES",
            "ROAD_TAX",
            "BIG_TICKET",
            "BASE_RESERVE",
            "DEPRECIATION",
          ]),
          label: z.string(),
          annual_eur: z.number().nullable(),
          five_year_eur: z.number().nullable(),
          basis: BasisSchema,
          inputs: z.array(z.string()),
          sources: z.array(SourceRefSchema),
          // spec 006: the energy split (electricity / fuel) and the inputs that stop the computation
          parts: z.array(EnergyPartSchema).nullish(),
          missing: z.array(z.string()).nullish(),
        }),
      ),
    }),
  ),
});

export const ReliabilityBlockSchema = z.object({
  type: z.literal("reliability"),
  title: z.string(),
  cars: z.array(
    z.object({
      car_id: z.string(),
      label: z.string(),
      minimum_met: z.boolean(),
      issues: z.array(
        z.object({
          component: z.string(),
          description: z.string(),
          recurrence: z.enum(["RECURRING", "ISOLATED"]),
          severity: z.enum(["LOW", "MEDIUM", "HIGH"]),
          age_window: z.string().nullable(),
          sources: z.array(SourceRefSchema),
        }),
      ),
      stats: z.array(
        z.object({
          source: z.string(),
          metric: z.string(),
          value: z.string(),
          year: z.number().nullable(),
          url: z.string(),
        }),
      ),
      none_found: z.boolean(),
    }),
  ),
});

const ReviewPointSchema = z.object({
  tag: z.string(),
  text: z.string(),
  recurring: z.boolean(),
  sources: z.array(SourceRefSchema),
});

export const ReviewsBlockSchema = z.object({
  type: z.literal("reviews"),
  title: z.string(),
  cars: z.array(
    z.object({
      car_id: z.string(),
      label: z.string(),
      minimum_met: z.boolean(),
      review_count: z.number(),
      source_count: z.number(),
      pros: z.array(ReviewPointSchema),
      cons: z.array(ReviewPointSchema),
    }),
  ),
});

export const EngineeringBlockSchema = z.object({
  type: z.literal("engineering"),
  title: z.string(),
  cars: z.array(
    z.object({
      car_id: z.string(),
      label: z.string(),
      items: z.array(
        z.object({
          key: z.string(),
          label: z.string(),
          display: z.string(),
          confidence: ConfidenceSchema,
          sources: z.array(SourceRefSchema),
        }),
      ),
      // spec 004 FR-004: what the drivetrain technology means (editorial config text)
      explainers: z
        .array(
          z.object({
            key: z.string(),
            title: z.string(),
            text: z.string(),
            consumption: z.string().nullish(),
            reliability: z.string().nullish(),
            feel: z.string().nullish(),
            source: z.string(),
          }),
        )
        .default([]),
    }),
  ),
});

export const ManufacturerBlockSchema = z.object({
  type: z.literal("manufacturer"),
  title: z.string(),
  makes: z.array(
    z.object({
      make: z.string(),
      facts: z.array(
        z.object({
          kind: z.string(), // HISTORY | KEY_MODEL | MARKET_POSITION | MARKET_SHARE | FINANCIAL | … (spec 004)
          text: z.string(),
          year: z.number().nullish(),
          sources: z.array(SourceRefSchema),
        }),
      ),
      insufficient: z.boolean().nullish(),
    }),
  ),
});

// spec 004 FR-005: value left after 3 and 5 years, sourced or the labelled depreciation curve
export const ValueRetentionBlockSchema = z.object({
  type: z.literal("value_retention"),
  title: z.string(),
  cars: z.array(
    z.object({
      car_id: z.string(),
      label: z.string(),
      points: z.array(
        z.object({
          years: z.number(),
          share: z.number().nullable(),
          eur: z.number().nullable(),
          basis: z.enum(["SOURCED", "ASSUMPTION"]),
          market: z.string(),
          sources: z.array(SourceRefSchema.partial().passthrough()).default([]),
          low: z.number().nullish(),
          high: z.number().nullish(),
        }),
      ),
      insufficient: z.boolean().optional(), // spec 006 FR-018: a recent make, no resale data and no curve
    }),
  ),
});

// spec 003 US3: does the request fit the user's budget and needs?
export const FeasibilityBlockSchema = z.object({
  type: z.literal("feasibility"),
  title: z.string(),
  constraints: z.array(z.string()),
  cars: z.array(
    z.object({
      car_id: z.string(),
      label: z.string(),
      checks: z.array(
        z.object({
          check: z.enum([
            "BUDGET",
            "RUNNING_COST",
            "USAGE_SPACE",
            "USAGE_POWER",
            "USAGE_RANGE",
          ]),
          label: z.string(),
          verdict: z.enum([
            "FITS",
            "DOES_NOT_FIT",
            "USED_ONLY",
            "OTHER_CLASS",
            "UNKNOWN",
          ]),
          summary: z.string(),
          compared: z.array(
            z.object({
              label: z.string(),
              value: z.number().nullable(),
              unit: z.string(),
              basis: BasisSchema,
              sources: z.array(SourceRefSchema),
              inputs: z.array(z.string()),
            }),
          ),
          used_age: z
            .object({
              from_years: z.number(),
              to_years: z.number(),
              basis: z.enum(["EDITORIAL", "ASSUMPTION"]),
            })
            .nullish(),
          missing: z.array(z.string()).nullish(),
        }),
      ),
    }),
  ),
});

// spec 004 FR-031: one-tap answers under a question (closest models, "remove this car", "choose for me")
export const QuickRepliesBlockSchema = z.object({
  type: z.literal("quick_replies"),
  question: z.string().nullish(), // spec 004 FR-018: a question about the user under the report
  items: z.array(
    z.object({
      id: z.string().nullish(), // spec 013 T013: the option's id, sent instead of guessing from the words
      label: z.string(),
      text: z.string(),
      suggested: z.boolean().nullish(), // spec 005 FR-024: a model the user did not name
      reason: z.string().nullish(),
      typing: z.boolean().nullish(), // "another one (I'll type it)": focuses the composer, sends nothing
    }),
  ),
});

// spec 004 FR-001: the verdict card, built by code (contracts/report-blocks-and-protocol.md)
export const VerdictBlockSchema = z.object({
  type: z.literal("verdict"),
  headline: z.string(),
  pick_car_id: z.string().nullable(),
  tie: z.boolean(),
  reasons: z
    .array(z.object({ text: z.string(), insight_id: z.string() }))
    .default([]),
  trade_off: z
    .object({
      text: z.string(),
      numbers: z
        .array(
          z.object({ label: z.string(), value: z.number(), unit: z.string() }),
        )
        .default([]),
    })
    .nullable()
    .default(null),
  confidence: z.enum(["HIGH", "MEDIUM", "LOW"]),
  confidence_reason: z.string(),
  would_change: z.string().nullable().default(null),
  gaps: z.array(z.string()).default([]),
  profile_notes: z.array(z.string()).default([]),
  find: z.boolean().default(true), // spec 007 F: false when a deeper search already found nothing more
  best_if_budget: z.string().nullable().default(null),
  // spec 006: DGT environmental label per car and the break-even of an electrified car
  labels: z
    .record(z.string(), z.object({ label: z.string(), rule: z.string(), source_url: z.string().nullish() }))
    .nullish(),
  break_even: z
    .object({
      electrified_car_id: z.string(),
      against_car_id: z.string(),
      electrified_label: z.string().nullish(),
      against_label: z.string().nullish(),
      verdict: z.enum(["YEARS", "NEVER", "ALREADY_CHEAPER", "CHEAPER_TO_BUY", "UNKNOWN"]),
      years: z.number().nullable(),
      beyond_ownership: z.boolean().default(false),
      inputs: z.array(z.string()).default([]),
    })
    .nullish(),
});

// spec 006 US7: the compact electric section (contracts/blocks-electric-and-tco.md); null = not found
const n = z.number().nullish();
export const ElectricBlockSchema = z.object({
  type: z.literal("electric"),
  title: z.string(),
  rows: z.array(z.string()),
  cars: z.array(
    z.object({
      car_id: z.string(),
      label: z.string(),
      powertrain: z.string(),
      values: z.object({
        battery: z.object({ usable_kwh: n, gross_kwh: n, chemistry: z.string().nullish() }),
        range: z.object({ wltp_km: n, real_km: n, real_basis: z.string().nullish(), how: z.string().nullish() }),
        consumption: z.object({ kwh_per_100km: n, real_kwh_per_100km: n }),
        charging_home: z.object({ ac_kw: n, full_h: n }),
        charging_dc: z.object({ peak_kw: n, min_10_80: n }),
        electric_share: z.object({ share: n, inputs: z.array(z.string()).default([]) }),
        cost_per_100km: z.object({ used_eur: n, home_eur: n, public_eur: n, missing: z.array(z.string()).default([]) }),
        label: z.object({ label: z.string(), rule: z.string() }).nullish(),
      }),
    }),
  ),
  not_electric: z
    .array(z.object({ car_id: z.string(), label: z.string(), cost_per_100km_eur: n }))
    .default([]),
  notes: z.array(z.string()).default([]),
  // spec 006 US5: market incentives with dates; the status comes from the dates on the server
  incentives: z
    .array(
      z.object({
        key: z.string(),
        label: z.string(),
        status: z.enum(["ACTIVE", "EXPIRED", "UNKNOWN"]),
        amount_eur: n,
        percent: n,
        valid_to: z.string().nullable(),
        source_url: z.string().nullable(),
        as_of: z.string(),
        subtractable: z.boolean(),
      }),
    )
    .default([]),
});

// spec 004 FR-014: one "what we know" panel per report
export const DataPanelBlockSchema = z.object({
  type: z.literal("data_panel"),
  cars: z.array(
    z.object({
      car_id: z.string(),
      car_key: z.string(),
      label: z.string(),
      values: z.number(),
      areas: z.array(
        z.object({
          area: z.string(),
          status: z.enum(["COMPLETE", "PARTIAL", "MISSING", "UNAVAILABLE"]),
          reason: z.string().nullable(),
          findable: z.boolean(),
          // spec 011 FR-022 (010 T067): an area without an accepted value names the sources its research read
          tried: z
            .array(z.object({ domain: z.string(), outcome: z.string(), reason: z.string().nullish() }))
            .nullish(),
        }),
      ),
    }),
  ),
  changed: z.string().nullable(),
});

// spec 004 FR-020: next steps
export const SuggestionsBlockSchema = z.object({
  type: z.literal("suggestions"),
  items: z.array(
    z.object({
      id: z.string(),
      label: z.string(),
      request: z.object({
        kind: z.string(),
        text: z.string(),
        focus_cars: z.array(z.string()).nullish(),
        areas: z.array(z.string()).nullish(),
      }),
    }),
  ),
});

export const BlockSchema = z.discriminatedUnion("type", [
  AgreedBlockSchema,
  SuggestionsBlockSchema,
  ValueRetentionBlockSchema,
  DataPanelBlockSchema,
  VerdictBlockSchema,
  QuickRepliesBlockSchema,
  FeasibilityBlockSchema,
  SpecTableBlockSchema,
  MetricBarsBlockSchema,
  RaceChartBlockSchema,
  ProfileScoresBlockSchema,
  MaintenanceBlockSchema,
  SourcesBlockSchema,
  NoticeBlockSchema,
  CaseSummaryBlockSchema,
  CriteriaScoresBlockSchema,
  TcoBlockSchema,
  ReliabilityBlockSchema,
  ReviewsBlockSchema,
  EngineeringBlockSchema,
  ManufacturerBlockSchema,
  ElectricBlockSchema,
]);
/** Layout of a block for the user's profile (spec 004 FR-002): its collapsible section and depth. */
export type BlockMeta = { section?: string; open?: boolean; depth?: string };
export type Block = z.infer<typeof BlockSchema> & BlockMeta;
export type BlockOf<T extends Block["type"]> = Extract<Block, { type: T }>;

const KNOWN_BLOCK_TYPES = new Set<string>(
  BlockSchema.options.map((o) => o.shape.type.value),
);

/**
 * Parse a raw block list. Unknown block types are silently dropped; known
 * types that fail validation are dropped with a console warning, so one bad
 * block never hides the rest of the answer.
 */
export function parseBlocks(raw: unknown): Block[] {
  if (!Array.isArray(raw)) return [];
  const out: Block[] = [];
  for (const item of raw) {
    const type =
      typeof item === "object" && item !== null
        ? (item as { type?: unknown }).type
        : undefined;
    if (typeof type !== "string" || !KNOWN_BLOCK_TYPES.has(type)) continue;
    const res = BlockSchema.safeParse(item);
    if (res.success) {
      const m = item as BlockMeta;
      const meta: BlockMeta = {};
      if (typeof m.section === "string") meta.section = m.section;
      if (typeof m.open === "boolean") meta.open = m.open;
      if (typeof m.depth === "string") meta.depth = m.depth;
      out.push({ ...res.data, ...meta });
    } else
      console.warn(
        `[automind] dropped invalid ${type} block`,
        res.error.issues,
      );
  }
  return out;
}

/** blocks are validated element-wise via parseBlocks, so they are `unknown` at envelope level */
const RawBlocks = z.array(z.unknown()).default([]).transform(parseBlocks);

export const StageSchema = z.enum([
  "understanding",
  "asking",
  "resolving",
  "cache",
  "researching",
  "searching",
  "reading",
  "relevance",
  "validating",
  "followup",
  "feasibility",
  "estimating",
  "computing",
  "analyzing",
  "composing",
  "done",
]);
export type Stage = z.infer<typeof StageSchema>;

/** v2 envelope: every server message carries a per-chat `seq` and its `turn_id` (both optional for v1). */
const Envelope = {
  seq: z.number().int().optional(),
  turn_id: z.string().nullish(),
};

export const StatusMsgSchema = z.object({
  ...Envelope,
  type: z.literal("status"),
  stage: StageSchema,
  text: z.string(),
  car: z.string().nullish(),
  area: z.string().nullish(),
});
export type StatusMsg = z.infer<typeof StatusMsgSchema>;

// Every turn action the backend may send (backend `domain.decision.ActionKind`). A message whose action is not listed
// is dropped as invalid, so a new backend kind must be added here (spec 013 T041: ANSWER_AND_REASK, STOP).
export const ActionSchema = z.enum([
  "ANSWER_GENERAL",
  "ASK",
  "CONFIRM_VARIANTS",
  "CONFIRM_COST",
  "RESEARCH",
  "ANSWER_FROM_CONTEXT",
  "REPORT",
  "RESCORE",
  "FEASIBILITY",
  "CONFIRM_INTAKE",
  "SELECT_CANDIDATES",
  "ANSWER_AND_REASK",
  "STOP",
]);

export const AssistantMsgSchema = z.object({
  ...Envelope,
  type: z.literal("assistant_message"),
  message_id: z.string(),
  created_at: z.string(),
  text: z.string(),
  blocks: RawBlocks,
  action: ActionSchema.nullish(),
  language: z.string().nullish(), // spec 004 FR-024: drives the interface language
});

// spec 010 FR-035: the "Agreed" entry, saved by the server after a confirmation (the turn goes on)
export const AgreedMsgSchema = z.object({
  ...Envelope,
  type: z.literal("agreed"),
  message_id: z.string(),
  created_at: z.string(),
  text: z.string(),
  blocks: RawBlocks,
});

export const UserAckSchema = z.object({
  ...Envelope,
  type: z.literal("user_message_ack"),
  message_id: z.string(),
  created_at: z.string(),
});

export const ErrorMsgSchema = z.object({
  ...Envelope,
  type: z.literal("error"),
  text: z.string(),
  code: z.string().nullish(), // e.g. "chat_deleted"
});

/** The choices of "Change" on a car (spec 010 FR-037), from the catalog and the version ladder. */
const optionList = z.array(z.string()).default([]).catch([]);
export const CarOptionsSchema = z.object({
  generation: optionList,
  engine: optionList,
  gearbox: optionList,
  trim: optionList,
});
export type CarOptions = z.infer<typeof CarOptionsSchema>;
export type CarEditField = "generation" | "engine" | "gearbox" | "trim" | "not_this_car" | "remove";

/** The case file is rendered by the case panel; its inner shape is validated loosely (data-model §2). */
export const CaseCarSchema = z.object({
  key: z.string(),
  request_text: z.string().default(""),
  condition: ConditionSchema.default("UNKNOWN"),
  year: z.number().nullish(),
  age_years: z.number().nullish(),
  mileage_km: z.number().nullish(),
  variant_id: z.string().nullish(),
  label: z.string().nullish(),
  resolution: z
    .enum(["UNRESOLVED", "PROPOSED", "CONFIRMED", "AUTO_OK", "UNKNOWN_MODEL"])
    .catch("UNRESOLVED"),
  make: z.string().nullish(),
  model: z.string().nullish(),
  // spec 010 FR-036/FR-037: views added by the server (never stored in the case)
  variant_label: z.string().nullish(),
  options: CarOptionsSchema.nullish().catch(null),
});
export const CaseSchema = z
  .object({
    persona: PersonaSchema.default("UNKNOWN"),
    usage: z.array(z.string()).default([]),
    budget: z
      .object({
        max_eur: z.number().nullish(),
        note: z.string().nullish(),
        intent: z.enum(["NEW", "USED", "ANY", "UNKNOWN"]),
        currency: z.enum(["EUR", "GBP", "USD"]),
        kind: z.enum(["TOTAL", "MONTHLY"]),
      })
      .partial()
      .default({}),
    running_cost_limit: z
      .object({ amount_eur: z.number(), period: z.enum(["MONTH", "YEAR"]) })
      .nullish(),
    needs: z
      .object({
        passengers: z.number().nullish(),
        luggage: z.enum(["LOW", "MEDIUM", "HIGH"]),
        towing_kg: z.number().nullish(),
        daily_km: z.number().nullish(),
      })
      .partial()
      .default({}),
    annual_km: z.number().default(15000),
    depth: z.enum(["QUICK", "STANDARD", "DEEP"]).default("STANDARD"),
    priorities: z
      .array(
        z.object({
          criterion: z.string(),
          strength: z.enum(["LOW", "MEDIUM", "HIGH"]),
          source: z.string(),
        }),
      )
      .default([]),
    weights: z.record(z.string(), z.number()).default({}),
    weights_overridden: z.boolean().default(false),
    // spec 007: how each profile field is known, and the ownership period
    basis: z
      .record(z.string(), z.enum(["STATED", "INFERRED", "ASSUMED"]))
      .default({}),
    ownership_years: z.number().nullish(),
    unmapped_wishes: z.array(z.string()).default([]),
    rates_override: z.record(z.string(), z.number().nullish()).default({}),
    cars: z.array(CaseCarSchema).default([]),
    // spec 004 FR-029: the equipment level all cars are compared at
    compare_level: z.enum(["BASE", "MID", "TOP"]).catch("BASE").default("BASE"),
    compare_level_source: z
      .enum(["DEFAULT", "USER_TRIM"])
      .catch("DEFAULT")
      .default("DEFAULT"),
  })
  .passthrough();
export type CaseFile = z.infer<typeof CaseSchema>;
export type CaseCar = z.infer<typeof CaseCarSchema>;

export const CaseFileMsgSchema = z.object({
  ...Envelope,
  type: z.literal("case_file"),
  version: z.number(),
  case: CaseSchema,
  changes: z.array(z.string()).default([]),
});

// spec 005 FR-019: the intake confirmation card (contracts/intake-protocol.md)
export const CardItemSchema = z.object({
  field: z.string(),
  value: z.string(),
  basis: z
    .enum(["STATED", "INFERRED", "LOOKED_UP", "ASSUMED"])
    .catch("ASSUMED"),
  evidence: z.string().nullish(),
  source: z
    .object({ name: z.string().nullish(), url: z.string().nullish() })
    .nullish(),
  changed: z.boolean().nullish(),
  before: z.string().nullish(),
  options: z.array(z.string()).nullish(),
});
export type CardItem = z.infer<typeof CardItemSchema>;
export const IntakeCardSchema = z.object({
  cars: z.array(
    z.object({
      key: z.string(),
      display_name: z.string(),
      items: z.array(CardItemSchema),
    }),
  ),
  profile: z.array(CardItemSchema).default([]),
});
export type IntakeCard = z.infer<typeof IntakeCardSchema>;

export const ConfirmRequestSchema = z.object({
  ...Envelope,
  type: z.literal("confirm_request"),
  request_id: z.string().optional(),
  // known: variants | cost | limit | feasibility; unknown kinds are shown with their option buttons
  kind: z.string(),
  text: z.string(),
  options: z
    .array(
      z.object({
        id: z.string(),
        label: z.string(),
        detail: z.string().nullish(),
      }),
    )
    .default([]),
  estimate: z
    .object({
      eur: z.number(),
      cars: z.number(),
      areas: z.array(z.string()),
      depth: z.string(),
    })
    .nullish(),
  card: IntakeCardSchema.nullish().catch(null),
});
export type ConfirmRequest = z.infer<typeof ConfirmRequestSchema>;

export const UsageMsgSchema = z.object({
  ...Envelope,
  type: z.literal("usage"),
  llm_calls: z.number(),
  input_tokens: z.number(),
  output_tokens: z.number(),
  search_calls: z.number(),
  cost_eur: z.number(),
});
export type Usage = z.infer<typeof UsageMsgSchema>;

export const TurnCancelledSchema = z.object({
  ...Envelope,
  type: z.literal("turn_cancelled"),
});

// spec 007 J (T074): a panel edit could not recompute the report
export const RescoreFailedSchema = z.object({
  ...Envelope,
  type: z.literal("rescore_failed"),
  reason: z.string().default(""),
});

// spec 004 FR-022: the result of "this is wrong" on a value
export const ChallengeResultSchema = z.object({
  ...Envelope,
  type: z.literal("challenge_result"),
  outcome: z.enum(["CONFIRMED", "CORRECTED", "REMOVED", "UNRESOLVED"]),
  attribute: z.string(),
  car_id: z.string().nullish(),
  area: z.string().nullish(),
  before: z.string().nullish(),
  after: z.string().nullish(),
  sources: z.array(z.string()).default([]),
  rejected: z
    .array(z.object({ source: z.string(), value: z.string(), why: z.string() }))
    .default([]),
});

// spec 010 US2: the server recorded (or ignored) a "bad source" mark
export const FeedbackAckSchema = z.object({
  ...Envelope,
  type: z.literal("feedback_ack"),
  kind: z.literal("bad_source"),
  url: z.string(),
  ignored: z.boolean().nullish(),
});
export type FeedbackAck = z.infer<typeof FeedbackAckSchema>;
export type ChallengeResult = z.infer<typeof ChallengeResultSchema>;

// spec 004 FR-023: one cell of the car × area research grid
export const ProgressMsgSchema = z.object({
  ...Envelope,
  type: z.literal("progress"),
  car: z.string(),
  car_key: z.string(),
  area: z.string(),
  state: z.enum([
    "queued",
    "searching",
    "reading",
    "done",
    "partial",
    "failed",
    "paused",
  ]),
  accepted: z.number().nullish(),
  round: z.number().default(0),
});
export type ProgressMsg = z.infer<typeof ProgressMsgSchema>;

export const ServerMsgSchema = z.discriminatedUnion("type", [
  AgreedMsgSchema,
  ProgressMsgSchema,
  ChallengeResultSchema,
  FeedbackAckSchema,
  StatusMsgSchema,
  AssistantMsgSchema,
  UserAckSchema,
  ErrorMsgSchema,
  CaseFileMsgSchema,
  ConfirmRequestSchema,
  UsageMsgSchema,
  TurnCancelledSchema,
  RescoreFailedSchema,
]);
export type ServerMsg = z.infer<typeof ServerMsgSchema>;

const KNOWN_MSG_TYPES = new Set<string>(
  ServerMsgSchema.options.map((o) => o.shape.type.value),
);

/** Validate one incoming server message. Returns null for unknown or invalid messages. */
export function parseServerMsg(raw: unknown): ServerMsg | null {
  const res = ServerMsgSchema.safeParse(raw);
  if (res.success) return res.data;
  const type =
    typeof raw === "object" && raw !== null
      ? (raw as { type?: unknown }).type
      : undefined;
  if (typeof type === "string" && KNOWN_MSG_TYPES.has(type)) {
    console.warn(`[automind] invalid ${type} message`, res.error.issues);
  }
  return null;
}

export const ChatMessageSchema = z.object({
  turn_id: z.string().nullish(),
  role: z.enum(["user", "assistant"]),
  message_id: z.string(),
  created_at: z.string(),
  text: z.string(),
  blocks: RawBlocks,
});
export type ChatMessage = z.infer<typeof ChatMessageSchema>;

export const HistorySchema = z.object({
  messages: z.array(z.unknown()).transform((items) =>
    items.flatMap((m) => {
      const r = ChatMessageSchema.safeParse(m);
      return r.success ? [r.data] : [];
    }),
  ),
});

export type UserMessageOut = {
  type: "user_message";
  message_id: string;
  text: string;
  option_id?: string; // spec 013 T013: a tapped quick reply sends the option's id; the text is only shown
};
export type HelloOut = { type: "hello"; last_seq: number };
export type ConfirmOut = {
  type: "confirm";
  request_id?: string;
  choice: string;
  text?: string | null;
};
export type CancelOut = { type: "cancel"; turn_id?: string | null };
export type FindOut = {
  type: "find";
  focus_cars: string[];
  areas: string[];
  text?: string;
  message_id?: string;
};
export type RatingOut = {
  type: "rating";
  message_id: string;
  rating: number;
  note: string;
};
export type ChallengeOut = {
  type: "challenge";
  car_id: string;
  attribute: string;
  text: string;
};
/** spec 010 US2 (contracts/ws-feedback.md): mark a source of an answer as bad. */
export type BadSourceOut = {
  type: "bad_source";
  message_id: string;
  url: string;
  car_id?: string;
  attribute?: string;
  area?: string;
  text?: string;
};
export type IntakeEditOut = {
  type: "intake_edit";
  request_id?: string;
  car_key: string | null;
  field: string;
  value: string;
};
/** spec 010 FR-037: "Change" on a car, applied by code on the server. */
export type CarEditOut = {
  type: "car_edit";
  message_id?: string;
  car_key: string;
  field: CarEditField;
  value?: string;
};
export type ClientMsg =
  | CarEditOut
  | UserMessageOut
  | HelloOut
  | ConfirmOut
  | CancelOut
  | FindOut
  | RatingOut
  | ChallengeOut
  | BadSourceOut
  | IntakeEditOut;
