(module
 ;; Pure question ABI: bits 0..7 = first operand, 8..15 = second,
 ;; 16..23 = product. 121 problems in a permuted cycle.
 (func (export "exercise") (param $n i32) (result i32)
   (local $a i32) (local $b i32)
   local.get $n i32.const 121 i32.rem_u
   i32.const 37 i32.mul i32.const 49 i32.add i32.const 121 i32.rem_u
   local.tee $n i32.const 11 i32.rem_u i32.const 2 i32.add local.set $a
   local.get $n i32.const 11 i32.div_u i32.const 2 i32.add local.set $b
   local.get $a local.get $b i32.const 8 i32.shl i32.or
   local.get $a local.get $b i32.mul i32.const 16 i32.shl i32.or))
