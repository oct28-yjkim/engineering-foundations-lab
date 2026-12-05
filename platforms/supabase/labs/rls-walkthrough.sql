-- Run as the local Supabase postgres role, in a dedicated lab project.
-- All changes roll back. Stop on any unexpected error.
BEGIN;
CREATE TABLE public.efl_rls_walkthrough (
  id integer PRIMARY KEY,
  owner_id uuid NOT NULL,
  title text NOT NULL
);
ALTER TABLE public.efl_rls_walkthrough ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.efl_rls_walkthrough FROM anon, authenticated;
GRANT SELECT ON public.efl_rls_walkthrough TO anon, authenticated;
GRANT UPDATE (title) ON public.efl_rls_walkthrough TO authenticated;
CREATE POLICY owner_read ON public.efl_rls_walkthrough
  FOR SELECT TO authenticated USING ((SELECT auth.uid()) = owner_id);
CREATE POLICY owner_update ON public.efl_rls_walkthrough
  FOR UPDATE TO authenticated
  USING ((SELECT auth.uid()) = owner_id)
  WITH CHECK ((SELECT auth.uid()) = owner_id);
INSERT INTO public.efl_rls_walkthrough VALUES
  (1, '00000000-0000-0000-0000-000000000001', 'alpha'),
  (2, '00000000-0000-0000-0000-000000000002', 'beta');

-- A: exactly row 1; own title update succeeds; row 2 update affects zero rows.
SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-000000000001","role":"authenticated"}', true);
SELECT id, title FROM public.efl_rls_walkthrough ORDER BY id;
UPDATE public.efl_rls_walkthrough SET title = 'alpha-updated' WHERE id = 1 RETURNING id, title;
UPDATE public.efl_rls_walkthrough SET title = 'forbidden' WHERE id = 2 RETURNING id, title;

-- B: exactly row 2, still beta.
SELECT set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-000000000002","role":"authenticated"}', true);
SELECT id, title FROM public.efl_rls_walkthrough ORDER BY id;

-- No session: SELECT is permitted by GRANT, but no policy permits a row.
RESET ROLE;
SET LOCAL ROLE anon;
SELECT set_config('request.jwt.claims', '{}', true);
SELECT id, title FROM public.efl_rls_walkthrough ORDER BY id;

-- Independent privileged observation: row 2 was not changed.
RESET ROLE;
SELECT id, title FROM public.efl_rls_walkthrough ORDER BY id;
ROLLBACK;
