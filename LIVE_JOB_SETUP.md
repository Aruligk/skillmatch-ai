# SkillMatch AI — live jobs upgrade

These are replacement/additional files for the existing GitHub repository (main at ecb8c7509dcaac360716fd73ba15918065747a2c). Keep all other project files, including the models and dataset.

## Set up
1. Extract this archive into the existing local skillmatch-ai folder, preserving folders. Replace existing files when prompted. Do not delete unrelated files.
2. Create a RapidAPI account and subscribe to a JSearch plan:
   https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch
   Review its current request limits, pricing and any overage terms before subscribing.
3. In Render, open the existing SkillMatch AI web service → Environment → Add Environment Variable. Set the name to JSEARCH_API_KEY and the value to your RapidAPI key. Keep existing SECRET_KEY unchanged. Never commit your API key.
4. From your local project directory, run:
   ```powershell
   git status
   git add app.py job_search.py static/css/style.css static/css/discovery.css templates/index.html templates/history.html templates/results.html templates/login.html templates/register.html templates/landing.html templates/jobs.html test_job_search.py test_discovery_routes.py LIVE_JOB_SETUP.md
   git commit -m "Add public homepage and live resume-based job discovery"
   git push origin main
   ```
5. Deploy the latest commit on Render if auto-deploy is disabled. Keep your existing start/build commands.

## Verify
- Open /: public responsive homepage.
- Sign in: /dashboard retains the old resume matcher, evaluation metrics and history.
- Open Find Jobs: upload a text-based PDF, DOCX or TXT resume; choose location (India), employment type and remote option, then search.
- Open a saved compatibility report and click Find matching jobs. The detected resume skills are preloaded, so a new upload is unnecessary.
- Check a real listing, its company, publisher, skill match, skill gaps and application link.
- If the API key is missing/inactive or quota is exhausted, an explanatory message appears instead of fabricated listings.
- Check the home page and job results on a phone. Responsive CSS is included but browser-based visual verification was not possible in the build environment.

## Scope and limitations
- One search retrieves one page of JSearch listings from the past month in India. Listings are sourced via Google for Jobs, not directly from LinkedIn or Indeed.
- Role suggestions are rule-based from the existing skill dictionary. Live scores are percentage overlap with skills explicitly detected in the listing text, not the original hybrid compatibility score or a hiring prediction.
- Only the role/location/filters are sent to JSearch; the resume and comparison stay on the application server.
- An existing signed-in account can send requests; configure provider usage limits and consider stronger rate limiting before opening the site widely.
- Seven automated tests pass using simulated API responses and a stub of the existing heavyweight NLP model in the route test. Actual provider and AI integration must be verified after deployment.

Run tests with `python -m unittest test_job_search test_discovery_routes -v`.
