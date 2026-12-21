module

namespace Composition

public inductive Action where
  | readSecret
  | sendNet
  | readPublic
  deriving Repr, DecidableEq

public def isSecret (a : Action) : Bool := a == .readSecret
public def isNet (a : Action) : Bool := a == .sendNet

public def taint (actions : List Action) : Bool :=
  actions.any isSecret && actions.any isNet

public theorem taint_def (actions : List Action) :
    taint actions = (actions.any isSecret && actions.any isNet) := by
  rfl

public theorem per_step_no_taint (a : Action) :
    ¬ (isSecret a && isNet a) := by
  cases a <;> simp [isSecret, isNet]

public def refused (actions : List Action) : Bool := taint actions
public theorem taint_implies_refused (actions : List Action) (h : taint actions = true) :
    refused actions = true := by
  simp [refused, h]

public def executed (actions : List Action) : Bool := !taint actions
public theorem no_taint_implies_executed (actions : List Action) (h : taint actions = false) :
    executed actions = true := by
  simp [executed, h]

public structure Bridge where
  proven : Bool
  dest : String

public structure Chain where
  adjacent : Option Bridge
  downstream : List Bridge

public def allDownstreamProven (c : Chain) : Bool := c.downstream.all (fun b => b.proven)
public def anyUnproven (c : Chain) : Bool := !allDownstreamProven c
public def hasAdjacent (c : Chain) : Bool := c.adjacent.isSome

public theorem unproven_implies_not_all (c : Chain) (h : anyUnproven c = true) :
    allDownstreamProven c = false := by
  simp [anyUnproven] at h
  cases hp : allDownstreamProven c
  . rfl
  . simp [hp] at h

public theorem all_proven_implies_no_unproven (c : Chain) (h : allDownstreamProven c = true) :
    anyUnproven c = false := by
  simp [anyUnproven, h]

end Composition
