export const arms = ['literal_seed0', 'canonical_seed0', 'exchange', 'best16', 'cut_optimum'];

export function evaluatePartition(record, partition) {
  if (!Array.isArray(partition) || partition.length !== record.qubits ||
      partition.some(group => !Number.isInteger(group) || group < 0 || group > 2)) {
    throw new Error('Choose one of the three arrays for every qubit.');
  }
  const occupancy = [0, 0, 0];
  partition.forEach(group => occupancy[group]++);
  const feasible = occupancy.every(count => count <= record.capacity);
  const total = record.edges.reduce((sum, [, , weight]) => sum + BigInt(weight), 0n);
  const crossing = record.edges.reduce((sum, [a, b, weight]) =>
    sum + (partition[a] !== partition[b] ? BigInt(weight) : 0n), 0n);
  const best = BigInt(record.optimum.numerator);
  return { occupancy, feasible, crossing: crossing.toString(),
    total: total.toString(), optimum: best.toString(),
    gap: feasible ? (best - crossing).toString() : null,
    fraction: Number(crossing * 100000000n / total) / 100000000 };
}

export function reviewRecord(record, arm, partition, note) {
  if (!arms.includes(arm)) throw new Error('Unknown saved comparison.');
  return {
    schema: 'cut-route-review-v1',
    benchmark: record.benchmark, benchmark_sha256: record.sha256,
    case_id: record.id, capacity: record.capacity, regime: record.regime,
    selected_saved_arm: arm, saved_observation: record.arms[arm],
    draft_partition: partition.slice(), draft_objective: evaluatePartition(record, partition),
    draft_routing_cost: null,
    scope: 'Draft partition scores are exact finite-objective calculations. Routing costs replay saved Qiskit runs and are not recomputed for draft edits. No physical atom routing or fidelity claim.',
    note: String(note).slice(0, 4000),
  };
}
