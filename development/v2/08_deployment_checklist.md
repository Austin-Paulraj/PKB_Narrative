# Deployment checklist

- [x] `.gitignore` covers runtime, data, views, local config, rar, env
- [x] Preflight script and tests exist
- [x] Local branch `v2-implementation` created and committed
- [ ] Adapter proven
- [ ] Live three-project runs completed
- [ ] Branch `v2-implementation` pushed
- [ ] PR opened into `main`
- [ ] Remote `main` verified after merge
- [x] Remote divergence reported; neither side discarded

Auth or adapter failure leaves the local branch intact and is reported rather than forced.
