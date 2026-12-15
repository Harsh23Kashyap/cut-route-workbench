import fs from 'node:fs';
import assert from 'node:assert/strict';
import { arms, evaluatePartition, reviewRecord } from './site-math.mjs';

const records = JSON.parse(fs.readFileSync(new URL('./annotation-amended-execution/cases.json', import.meta.url)));
let checked = 0;
for (const record of records) {
  for (const arm of arms) {
    const saved = record.arms[arm];
    const evaluated = evaluatePartition(record, saved.partition);
    assert.equal(evaluated.feasible, true);
    assert.equal(evaluated.crossing, saved.cut_numerator);
    assert.equal(BigInt(evaluated.gap), BigInt(record.optimum.numerator) - BigInt(saved.cut_numerator));
    const review = reviewRecord(record, arm, saved.partition, 'Check the routing cost separately.');
    assert.deepEqual(review.saved_observation, saved);
    assert.equal(review.draft_routing_cost, null);
    checked++;
  }
  const overflow = evaluatePartition(record, Array(record.qubits).fill(0));
  assert.equal(overflow.feasible, record.capacity >= record.qubits);
  assert.equal(overflow.crossing, '0');
  if (!overflow.feasible) assert.equal(overflow.gap, null);
  assert.throws(() => evaluatePartition(record, [0]));
  assert.throws(() => evaluatePartition(record, Array(record.qubits).fill(3)));
  assert.throws(() => evaluatePartition(record, Array(record.qubits).fill(0.5)));
  assert.throws(() => reviewRecord(record, 'unknown', record.arms.exchange.partition, ''));
}
const receipt = { state: 'passed', saved_arm_scores_checked: checked,
  all_exact_integer_objectives_match: true, invalid_input_and_capacity_guards: true,
  draft_route_cost_never_invented: true };
fs.writeFileSync(new URL('./browser-math-validation.json', import.meta.url), JSON.stringify(receipt, null, 2) + '\n');
console.log(receipt);
