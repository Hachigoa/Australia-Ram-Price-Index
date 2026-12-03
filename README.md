# AU RAM Watch 🇦🇺

Australian DDR4 / DDR5 RAM price tracker.

### Current setup
- GitHub Pages frontend
- Supabase PostgreSQL database
- Separate DDR4 / DDR5 views
- CL/CAS filter
- Capacity and New/Used filters
- Price and $/GB sorting
- No demo/sample RAM listings
- Read-only public frontend via Supabase RLS
- GitHub Actions deployment

### Setup
1. Create a free Supabase project.
2. Run [supabase/schema.sql](supabase/schema.sql) in the Supabase SQL Editor.
3. Put the Supabase project URL and **publishable/anon key** into [frontend/config.js](frontend/config.js).
4. GitHub Pages deploys the repository automatically.
5. Add real retailer data through permitted APIs, feeds, sitemaps, or public pages.

### Important
The repository does **not** contain Supabase secret/service-role keys.

Price collectors must respect each retailer's terms, robots/rate limits, authentication requirements, CAPTCHA and anti-bot controls. The project will not bypass those protections.

### Database
- `retailers`
- `ram_products`
- `price_snapshots`
- `current_ram_prices` view

The frontend remains empty until real price records exist in Supabase.
