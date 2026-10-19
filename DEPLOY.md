# Cómo publicar la app y cobrar

## 1. Publicar gratis en Streamlit Cloud (5 min)
1. Entra a https://share.streamlit.io e inicia sesión con tu GitHub.
2. **Create app** → repo `santiagofdzhdz-lab/markowitz-portfolio-optimization`, rama `streamlit-app` (o `main` si ya la fusionaste), archivo `app.py`.
3. En **Advanced settings → Secrets** pega (con tus datos reales):
   ```toml
   CHECKOUT_URL = "https://tu-tienda.lemonsqueezy.com/buy/xxxx"
   CONTACT_URL = "https://wa.me/549XXXXXXXXXX"
   ACCESS_CODES = "CODIGO1,CODIGO2"
   ```
4. **Deploy**. Te da un link tipo `https://<nombre>.streamlit.app` → ese va en tu bio de Instagram.

## 2. Cobrar con Apple Pay
**Opción rápida: Lemon Squeezy** (acepta Apple Pay / Google Pay / tarjeta, maneja impuestos).
1. Crea un producto digital "Acceso completo – Simulador de portafolio".
2. En el producto, en el mensaje de confirmación / email de compra, pon el código de acceso (uno de los de `ACCESS_CODES`).
3. Copia el link de checkout y ponlo en `CHECKOUT_URL`.

**Alternativa: Stripe Payment Link** (más barato, requiere cuenta Stripe a tu nombre).
Mismo flujo: en "After payment" muestra un mensaje con el código.

Para cambiar el código (si se comparte), edita `ACCESS_CODES` en Secrets y la app lo toma al instante.

## 3. Precio
Las comisiones tienen una parte fija por venta (~$0.30–0.50), así que $1 casi no deja ganancia.
Recomendado: **$5–9** por el acceso completo.

## Correr local
```bash
pip install -r requirements.txt
streamlit run app.py
```
