;; A minimal guest for the sandbox: CONFLICT when obligation meets prohibition,
;; COMPATIBLE otherwise. It is a boundary test, not a compatibility engine.
(module
  (func (export "evaluate") (param i32 i32) (result i32)
    local.get 0
    i32.const 0
    i32.eq
    local.get 1
    i32.const 1
    i32.eq
    i32.and
    if (result i32)
      i32.const 3
    else
      i32.const 0
    end))
