# FashionCLIP zero-shot tags vs. hand labels (n = 49 garments)

Model: `patrickjohncyh/fashion-clip`, zero-shot, no fine-tuning. Formality and warmth = expected level under the softmax over the prompts.

| Attribute | Agreement with hand labels |
|---|---|
| Slot (5 classes) | accuracy 98% |
| Colour family (8 classes) | accuracy 76% strict, 78% counting navy≈blue and grey≈black |
| Formality (1–5) | Spearman ρ = 0.80 (p = 6.5e-12) |
| Warmth (1–3) | Spearman ρ = 0.76 (p = 3.6e-10) |

Mean FashionCLIP formality per hand-labelled level: {1: 1.71, 2: 2.26, 3: 2.69, 4: 3.36, 5: 4.38}

Colour disagreements:
```
                     name colour clip_colour
  Khaki camo field jacket  green        navy
Olive parka with fur hood  green       brown
       Houndstooth blazer   grey       brown
       Breton striped tee  black        navy
         Black zip hoodie  black        navy
      Dark straight jeans   blue        navy
              Rust chinos    red       brown
       Khaki chino shorts  brown       green
   Maroon suede high-tops    red       brown
      Black Chelsea boots  black        navy
       Pinstripe snapback  white        navy
   Burgundy leather watch    red       brown
```
