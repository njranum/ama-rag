/**
 * Empty-state suggested-question chips (M3.4-01, L3 Decision 6).
 *
 * A curated subset of Layer 2's Phase-1 **should-answer** eval set (`query/eval_set.py`, M2.2-01) —
 * questions already verified to be covered by the indexed content, so a chip never demos a decline.
 * The eval set lives in the Python backend and can't be imported across the layer boundary, so this
 * is a hand-picked, provenance-tagged copy rather than a runtime import.
 *
 * Selection: each is drawn from the regenerated real should-answer set and clears the relevance
 * gate with margin on the real corpus (Gentrack 0.52, languages 0.57, role 0.45, Fix My Vibe 0.52 —
 * all well above the 0.325 gate, re-locked 2026-07-08), so a chip never demos a decline. The four
 * span experience / skills / hiring-fit / a signature project for a varied first impression.
 *
 * These are third-person by construction. A *second-person* chip ("Are you open to work?") is now
 * safe too — `query.normalise` rewrites it to third person before embedding — but any new chip must
 * still be verified against `python -m query.calibrate`, not assumed. The hero chips on the public
 * site (`../site/components/HeroAsk.tsx`) are a SEPARATE list that does not import this one; a
 * second-person chip added there was silently gate-refused for as long as it shipped.
 *
 * Regenerated from the synthetic Marlowe Finch set at the M4.2-03 content swap. The eval set lives
 * in the Python backend and can't be imported across the layer boundary, so this is a hand-picked,
 * provenance-tagged copy rather than a runtime import.
 */

export const SUGGESTED_QUESTIONS: readonly string[] = [
  "What did Nic do at Gentrack?",
  "What programming languages is Nic strongest in?",
  "What kind of role is Nic looking for?",
  "What is Fix My Vibe?",
];
