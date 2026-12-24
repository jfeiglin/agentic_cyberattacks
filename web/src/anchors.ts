// Addresses of the former chart library, and the dashboard section that now covers each chart.
const former: [RegExp, string][] = [
  [/^(operations-by-month|cumulative-operations|harness-|model-(families|trends))/, 'changing'],
  [/^(initial-access|outcome|step-|aggregate-|techniques|ai-|safeguard-|client-|model-access|responses)/, 'working'],
  [/^(victim-|attacker-origin|origin-|sector-|actor-types|operator-language)/, 'victims'],
  [/^field-coverage/, 'unknown'],
]
export const sectionFor = (hash: string) => {
  const id = hash.replace(/^#/, '')
  return former.find(([pattern]) => pattern.test(id))?.[1] ?? id
}
