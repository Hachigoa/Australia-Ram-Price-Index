# AU RAM Watch — Supabase Ready
Clean Australian RAM price tracker with NO demo/sample data.

Stack: GitHub Pages frontend + Supabase PostgreSQL + optional Python/GitHub Actions collectors.

Setup:
1. Create a free Supabase project.
2. Run supabase/schema.sql in Supabase SQL Editor.
3. Put your Supabase URL and publishable key in frontend/config.js.
4. Deploy the frontend folder to GitHub Pages.

The frontend starts empty until real listings are inserted into Supabase.

Tables: retailers, ram_products, price_snapshots.
View: current_ram_prices.
RLS is enabled; browser access is read-only.

Collectors are only a framework. Add adapters using permitted APIs, feeds, sitemaps, or public pages. Do not bypass CAPTCHA, login walls, anti-bot systems, rate limits, or marketplace restrictions.
