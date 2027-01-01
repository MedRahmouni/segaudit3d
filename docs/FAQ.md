# Frequently asked questions

## Why is Dice missing?

Two empty masks give a zero denominator. Keep the case in the count of undefined results. A missed nonempty reference gives Dice zero.

## Why is there no HD95?

Check `surface_status`. Distances require two nonempty surfaces and physical spacing. For NumPy inputs provide spacing in array axis order.

## Can one prediction recover several components?

Yes. A connected prediction can cover several reference components. Inspect false positives and possible bridges separately.

## Can I use the best threshold from my test sweep?

Choose the threshold on development cases and freeze it before final evaluation. Record the threshold and how you selected it.

## Can the toolkit validate registration?

Matching array shapes alone cannot establish anatomical alignment. Verify orientation, field of view and registration independently. The software is for research only.
