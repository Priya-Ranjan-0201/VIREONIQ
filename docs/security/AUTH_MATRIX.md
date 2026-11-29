# VIREONIQ Endpoint Authorization Matrix & IDOR/BOLA Inventory

> *Student research project. Not an official government system. Not safety-certified.*

Total Unique Endpoints Inventoried: **340**
Total Endpoints Taking Resource IDs (IDOR/BOLA vector targets): **48**

## 1. IDOR / BOLA High-Risk Endpoints (Resource ID in Path)

| HTTP Method | Endpoint Path | ID Parameters | Module Tag | Scoping & Ownership Enforcement |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/advanced/adversarial/{session_id}/debrief` | `session_id` | advanced | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/advanced/reverse-interview/{session_id}/ask` | `session_id` | advanced | Query-level filter (`user_id == current_user.id`) |
| `GET` | `/api/v1/advanced/reverse-interview/{session_id}/scorecard` | `session_id` | advanced | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/assessments/{session_id}/complete` | `session_id` | assessments | Query-level filter (`user_id == current_user.id`) |
| `GET` | `/api/v1/assessments/{session_id}/next-question` | `session_id` | assessments | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/assessments/{session_id}/respond` | `session_id` | assessments | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/calendar/sync-event/{event_id}` | `event_id` | calendar | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/career-os/signals/{signal_id}/dismiss` | `signal_id` | career-os | Query-level filter (`user_id == current_user.id`) |
| `DELETE` | `/api/v1/career-simulator/scenarios/{simulation_id}` | `simulation_id` | career-simulator | Query-level filter (`user_id == current_user.id`) |
| `GET` | `/api/v1/career-simulator/scenarios/{simulation_id}` | `simulation_id` | career-simulator | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/career-simulator/scenarios/{simulation_id}/convert-to-plan` | `simulation_id` | career-simulator | Query-level filter (`user_id == current_user.id`) |
| `GET` | `/api/v1/cohorts/groups/{group_id}/history` | `group_id` | cohort-mode | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/cohorts/sessions/{id}/feedback` | `id` | cohort-mode | Query-level filter (`user_id == current_user.id`) |
| `GET` | `/api/v1/community/challenge/{challenge_id}/leaderboard` | `challenge_id` | community | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/community/feed/{post_id}/like` | `post_id` | community | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/community/groups/{group_id}/join` | `group_id` | community | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/credentials/{credential_id}/revoke` | `credential_id` | credentials | Query-level filter (`user_id == current_user.id`) |
| `PATCH` | `/api/v1/crm/applications/{app_id}` | `app_id` | crm | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/crm/applications/{app_id}/events` | `app_id` | crm | Query-level filter (`user_id == current_user.id`) |
| `GET` | `/api/v1/extended/session-replay/{session_id}` | `session_id` | extended | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/extended/session-replay/{session_id}/annotate` | `session_id` | extended | Query-level filter (`user_id == current_user.id`) |
| `GET` | `/api/v1/faculty/classes/{id}/overview` | `id` | faculty | Query-level filter (`user_id == current_user.id`) |
| `GET` | `/api/v1/faculty/classes/{id}/students/{student_id}` | `id, student_id` | faculty | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/faculty/classes/{id}/students/{student_id}/nudge` | `id, student_id` | faculty | Query-level filter (`user_id == current_user.id`) |
| `GET` | `/api/v1/global/passport/{passport_id}` | `passport_id` | global | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/internships/tasks/{task_id}/submit` | `task_id` | internships | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/interventions/tasks/{task_id}/complete` | `task_id` | interventions | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/interventions/{plan_id}/replan` | `plan_id` | interventions | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/interview/{session_id}/answer` | `session_id` | interview | Query-level filter (`user_id == current_user.id`) |
| `GET` | `/api/v1/interview/{session_id}/scorecard` | `session_id` | interview | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/mentors/complete-session/{session_id}` | `session_id` | mentors | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/mentors/confirm-session/{session_id}` | `session_id` | mentors | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/mnc-interview/sessions/{session_id}/answer` | `session_id` | mnc-interview | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/mnc-interview/sessions/{session_id}/code/submit` | `session_id` | mnc-interview | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/mnc-interview/sessions/{session_id}/finalize` | `session_id` | mnc-interview | Query-level filter (`user_id == current_user.id`) |
| `GET` | `/api/v1/multilingual/bridge-coaching/{session_id}` | `session_id` | multilingual | Query-level filter (`user_id == current_user.id`) |
| `PATCH` | `/api/v1/notifications/{notification_id}/read` | `notification_id` | notifications | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/offers/generate/{session_id}` | `session_id` | offers | Query-level filter (`user_id == current_user.id`) |
| `GET` | `/api/v1/offers/{offer_id}/negotiate` | `offer_id` | offers | Query-level filter (`user_id == current_user.id`) |
| `DELETE` | `/api/v1/platform/api-keys/{key_id}` | `key_id` | platform-developer | Query-level filter (`user_id == current_user.id`) |
| `GET` | `/api/v1/recruiter-intel/shortlists/{job_id}` | `job_id` | recruiter-intel | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/recruiter-intel/shortlists/{shortlist_id}/notes` | `shortlist_id` | recruiter-intel | Query-level filter (`user_id == current_user.id`) |
| `GET` | `/api/v1/recruiter/candidates/{candidate_id}/report` | `candidate_id` | recruiter | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/referrals/accept/{referral_id}` | `referral_id` | referrals | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/referrals/decline/{referral_id}` | `referral_id` | referrals | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/referrals/log-outcome/{referral_id}` | `referral_id` | referrals | Query-level filter (`user_id == current_user.id`) |
| `POST` | `/api/v1/referrals/mark-submitted/{referral_id}` | `referral_id` | referrals | Query-level filter (`user_id == current_user.id`) |
| `GET` | `/api/v1/war-room/report/{college_id}` | `college_id` | war-room | Query-level filter (`user_id == current_user.id`) |

## 2. Complete Role x Endpoint Access Matrix

| Method | Endpoint Path | Anon | Student A (Owner) | Student B (Non-Owner) | Recruiter | Admin | Scoping Policy |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `GET` | `/` | ALLOW | ALLOW | ALLOW | ALLOW | ALLOW | N/A |
| `GET` | `/api/v1/admin/db-status` | DENY_401 | DENY_403 | DENY_403 | DENY_403 | ALLOW | System Wide |
| `GET` | `/api/v1/admin/metrics` | DENY_401 | DENY_403 | DENY_403 | DENY_403 | ALLOW | System Wide |
| `POST` | `/api/v1/advanced/adversarial/start` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/advanced/adversarial/{session_id}/debrief` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/advanced/code/execute` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/advanced/code/languages` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/advanced/reverse-interview/start` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/advanced/reverse-interview/{session_id}/ask` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/advanced/reverse-interview/{session_id}/scorecard` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/ai-observability/metrics` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/ai/copilot/chat` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/ai/evaluations/run` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/ai/observability` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/ai/tasks/execute` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/analytics/career-gps/calculate` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/analytics/log` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/analytics/overview` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/analytics/waitlist/join` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/assessments/history` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/assessments/start` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/assessments/{session_id}/complete` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/assessments/{session_id}/next-question` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/assessments/{session_id}/respond` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/auth/forgot-password` | ALLOW | ALLOW | ALLOW | ALLOW | ALLOW | N/A |
| `POST` | `/api/v1/auth/login` | ALLOW | ALLOW | ALLOW | ALLOW | ALLOW | N/A |
| `POST` | `/api/v1/auth/logout` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `DELETE` | `/api/v1/auth/me` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/auth/me` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/auth/mfa/disable` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/auth/mfa/enable` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/auth/mfa/setup` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/auth/mfa/verify` | ALLOW | ALLOW | ALLOW | ALLOW | ALLOW | N/A |
| `POST` | `/api/v1/auth/refresh` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/auth/register` | ALLOW | ALLOW | ALLOW | ALLOW | ALLOW | N/A |
| `POST` | `/api/v1/auth/resend-verification` | ALLOW | ALLOW | ALLOW | ALLOW | ALLOW | N/A |
| `POST` | `/api/v1/auth/reset-password` | ALLOW | ALLOW | ALLOW | ALLOW | ALLOW | N/A |
| `POST` | `/api/v1/auth/verify-email` | ALLOW | ALLOW | ALLOW | ALLOW | ALLOW | N/A |
| `GET` | `/api/v1/calendar/auth-url` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/calendar/callback` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/calendar/generate-ics` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/calendar/status` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/calendar/sync-event/{event_id}` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/career-goals` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/career-goals` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/career-goals/target-role` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/career-os/actions/execute` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/career-os/brief` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/career-os/disputes` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/career-os/goals` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/career-os/preferences` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/career-os/signals` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/career-os/signals/{signal_id}/dismiss` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/career-simulator/compare-paths` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/career-simulator/compare-scenarios` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/career-simulator/scenarios` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/career-simulator/scenarios` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `DELETE` | `/api/v1/career-simulator/scenarios/{simulation_id}` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/career-simulator/scenarios/{simulation_id}` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/career-simulator/scenarios/{simulation_id}/convert-to-plan` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/career-simulator/simulate` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/career-simulator/what-if` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/career-twin` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/career-twin/change-feed` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/career-twin/conflicts` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/career-twin/evidence` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/career-twin/forecast` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/career-twin/roles` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/career-twin/skills` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/career-twin/trajectory` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/career-twin/transitions` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/certification/demo/run` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/certification/models` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/certification/receipts` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/certification/scorecard` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/code/execute` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/code/languages` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/cohorts/feedback` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/cohorts/groups/{group_id}/history` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/cohorts/schedule-session` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/cohorts/sessions` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/cohorts/sessions` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/cohorts/sessions/{id}/feedback` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/college/dashboard` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/community/challenge/submit` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/community/challenge/today` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/community/challenge/{challenge_id}/leaderboard` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/community/feed` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/community/feed/post` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/community/feed/{post_id}/like` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/community/groups/create` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/community/groups/search` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/community/groups/{group_id}/join` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/companies/profiles` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/companies/{profile_key}/profile` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/credentials/` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/credentials/issue` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/credentials/public-key` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/credentials/verify-payload` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/credentials/verify/{public_reference}` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/credentials/{credential_id}/revoke` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/crm/analytics/funnel` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/crm/applications` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/crm/applications` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `PATCH` | `/api/v1/crm/applications/{app_id}` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/crm/applications/{app_id}/events` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/crm/offers` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/crm/offers/compare` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/cybersecurity/session/start` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/cybersecurity/tracks` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/earn/check-feature/{feature_name}` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/earn/contribution-options` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/earn/my-status` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/earn/submit-vernacular-content` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/employer-b2b/bias-free-candidates` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/employer-b2b/hidden-gems` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/employer-b2b/match-explanation` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/employer-truth/flag/{company_name}` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/employer-truth/leaderboard/{category}` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/employer-truth/my-experience-score` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/employer-truth/score/{company_name}` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/extended/award-xp` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/extended/leaderboard/{type}` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/extended/my-badges` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/extended/offer-letter` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/extended/offer-letter/latest` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/extended/session-replay/{session_id}` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/extended/session-replay/{session_id}/annotate` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/extended/skill-decay` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/faculty/classes` | DENY_401 | DENY_403 | DENY_403 | DENY_403 | ALLOW | User Scoped |
| `POST` | `/api/v1/faculty/classes` | DENY_401 | DENY_403 | DENY_403 | DENY_403 | ALLOW | User Scoped |
| `POST` | `/api/v1/faculty/classes/join` | DENY_401 | DENY_403 | DENY_403 | DENY_403 | ALLOW | User Scoped |
| `GET` | `/api/v1/faculty/classes/{id}/overview` | DENY_401 | DENY_403 | DENY_403 | DENY_403 | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/faculty/classes/{id}/students/{student_id}` | DENY_401 | DENY_403 | DENY_403 | DENY_403 | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/faculty/classes/{id}/students/{student_id}/nudge` | DENY_401 | DENY_403 | DENY_403 | DENY_403 | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/gamification/award-xp` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/gamification/leaderboard` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/gamification/leaderboard/{leaderboard_type}` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/gamification/profile` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/gap/analyze` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/gap/history` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/global/country-guide/{country_code}` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/global/generate-passport` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/global/my-passport` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/global/my-passport.pdf` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/global/opportunities` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/global/passport/{passport_id}` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/global/translate-credential` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/health` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/highschool/cohort-benchmarks` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/highschool/generate-trajectory` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/highschool/log-milestone` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/highschool/my-trajectory` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/highschool/refresh-for-market` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/internships/tasks` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/internships/tasks/{task_id}/submit` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/interventions/active` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/interventions/daily-mission` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/interventions/explainable-recommendations` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/interventions/feedback` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/interventions/generate` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/interventions/next-best-actions` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/interventions/tasks/{task_id}/complete` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/interventions/weekly-review` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/interventions/{plan_id}/replan` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/interview/cognitive-load` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/interview/history` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/interview/start` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/interview/{session_id}/answer` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/interview/{session_id}/scorecard` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/market/intelligence` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/market/salary-predict` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/market/skill-gap-resources` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/mentors/activate` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/mentors/complete-session/{session_id}` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/mentors/confirm-session/{session_id}` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/mentors/find` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/mentors/impact-stats` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/mentors/leaderboard` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/mentors/my-profile` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/mentors/my-sessions` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/mentors/request-session` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/meta-game/day-of-plan` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/meta-game/hiring-cycle` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/meta-game/rejection-recovery` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/missions/interventions` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/missions/interventions/generate` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/missions/task-toggle` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/missions/today` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/mnc-interview/adaptive-next` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/mnc-interview/blueprint` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/mnc-interview/coding/generate` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/mnc-interview/memory` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/mnc-interview/profiles` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/mnc-interview/sessions/start` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/mnc-interview/sessions/{session_id}/answer` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/mnc-interview/sessions/{session_id}/code/submit` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/mnc-interview/sessions/{session_id}/finalize` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/multilingual/bridge-coaching/{session_id}` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/multilingual/languages` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/multilingual/mark-vocabulary-mastered` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/multilingual/my-progression` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/multilingual/set-language` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/multilingual/vocabulary-cards` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/notifications` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/notifications/` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/notifications/reminders` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/notifications/reminders` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `PATCH` | `/api/v1/notifications/{notification_id}/read` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/offers/generate/{session_id}` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/offers/simulate-counter` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/offers/{offer_id}/negotiate` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/offline/bundle-version/{role_category}` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/offline/bundle/{role_category}` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/offline/sync` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/org/campaigns` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/org/capabilities` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/org/gaps/{competency}/tradeoffs` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/org/matrix` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/org/mobility` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/org/roles` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/org/roles` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/org/simulate` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/org/snapshots` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/org/snapshots` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/outcomes/candidate/progress` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/outcomes/events` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/outcomes/executive-insights` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/outcomes/funnel` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/parent-link/confirm` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/parent-link/pending` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/parent-link/request` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/parent-link/revoke` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/parent-link/status` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/parent/dashboard` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/passport/` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/passport/public/{share_token}` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/passport/revoke-share` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/passport/share` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/payments/order` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/payments/verify` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/platform/api-keys` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/platform/api-keys` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `DELETE` | `/api/v1/platform/api-keys/{key_id}` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/platform/connectors` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/platform/entitlements` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/platform/health` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/platform/webhooks` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/platform/webhooks` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/pressure/check-options` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/pressure/crisis-contacts` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/pressure/mood-checkin` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/privacy-security/account/delete` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/privacy-security/audit-logs` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/privacy-security/export` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/privacy-security/fairness-audit` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/privacy-security/preferences` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `PUT` | `/api/v1/privacy-security/preferences` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/psychometric/dna` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/psychometric/probability-history` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/psychometric/twin-results` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/readiness` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/readiness/bottlenecks` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/readiness/history` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/readiness/profile` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/rebirth/generate` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/rebirth/my-plan` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/rebirth/rewrite-resume` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/recommendations/jobs` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/recommendations/preferences` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/recommendations/stats` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/recruiter-intel/compare` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/recruiter-intel/discover` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/recruiter-intel/jobs` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/recruiter-intel/jobs` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/recruiter-intel/jobs/extract-requirements` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/recruiter-intel/shortlists` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/recruiter-intel/shortlists/{job_id}` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/recruiter-intel/shortlists/{shortlist_id}/notes` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/recruiter/candidates` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/recruiter/candidates/{candidate_id}/report` | DENY_401 | DENY_403 | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/referrals/accept/{referral_id}` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/referrals/best-candidates` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/referrals/create-match` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/referrals/decline/{referral_id}` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/referrals/incoming` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/referrals/log-outcome/{referral_id}` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `POST` | `/api/v1/referrals/mark-submitted/{referral_id}` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/api/v1/referrals/my-slots` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/referrals/stats` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/reports/benchmark` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/reports/export-pdf` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/resume-ab/generate-variants` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/resume-ab/report` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/resume-ab/telemetry` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/resume-builder/calculate-ats` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/resume-builder/feedback` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/resume-builder/generate` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/resume-builder/improve-section` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/resume-builder/metadata` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/resume-builder/optimize-mnc` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/resume-builder/parse-file` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/resume-builder/parse-text` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/resume/ats-score` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/resume/history` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/resume/jd-match` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/resume/rewrite` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/resume/upload` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/rl/state` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/rl/update` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/roi-gaps/next-best-actions` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/roi-gaps/prioritized` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/roi-gaps/recommendations/action` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/roles-intelligence` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/roles-intelligence/alignment` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/roles-intelligence/compare` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/roles-intelligence/detail` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/routing/application-plan` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/routing/company-equity/{company_name}` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/routing/company-intelligence/{company_name}` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/skill-decay/practice` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/skill-decay/status` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/skills/elevate` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/skills/infer-implicit-skills` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/skills/inventory` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/skills/portfolio-analyze` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/syllabus/optimize` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/system/features` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/system/features/{flag_key}/kill-switch` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/truth/company/{company_name}/{role_category}` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/truth/leaderboard` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/truth/my-contributions` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/truth/search` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `POST` | `/api/v1/truth/submit-debrief` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/vernacular/concepts` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/vernacular/concepts/{language}` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/vernacular/concepts/{language}/{concept_key}` | DENY_401 | ALLOW | ALLOW | ALLOW | ALLOW | User Scoped |
| `GET` | `/api/v1/war-room/report/{college_id}` | DENY_401 | ALLOW | DENY_403 | ALLOW | ALLOW | User/Tenant Scoped |
| `GET` | `/health` | ALLOW | ALLOW | ALLOW | ALLOW | ALLOW | N/A |
| `GET` | `/metrics` | ALLOW | ALLOW | ALLOW | ALLOW | ALLOW | N/A |
