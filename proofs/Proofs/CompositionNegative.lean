import Proofs.Composition

open Composition

example : taint [Action.readSecret, Action.sendNet] = false := by
  rfl

example : allDownstreamProven { adjacent := none, downstream := [{ proven := false, dest := "x" }] } = true := by
  rfl

example : hasAdjacent { adjacent := none, downstream := [] } = true := by
  rfl
