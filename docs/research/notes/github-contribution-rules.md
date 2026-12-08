# GitHub Contribution-Graph Rules and Honest Ways to Keep It Active (as of Dec 2026)

Research date: 2026-12-08. Primary sources are the live docs.github.com pages (free-pro-team "latest" versions) fetched on that date. None of the fetched pages showed a "last updated" date. Note that WebFetch returns summarized or paraphrased page text, so wording marked as quoted is close to the source but may not be exact. Check exact wording on the live page before quoting it publicly.

## 1. Exact counting rules: commits, issues, PRs, reviews, discussions

### Takeaway
A commit counts only if all three hold: (a) its **author email is linked to your account**, (b) it is in a **standalone (non-fork) repo**, and (c) it is on the **default branch or `gh-pages`**. You must also have a relationship with the repo: collaborator or org member, you forked it, or you opened an issue or PR in it. The graph uses the **author date** and the time zone in the commit timestamp. Contributions can take **up to 24 hours** to appear. Issues, PRs, PR reviews, and opened or answered discussions count only when they happen in a standalone repo. Creating or forking a repo always counts.

### Cited Findings
- "Always counted": creating a new repository and forking a repository. "Sometimes counted": opening an issue, proposing a pull request, submitting a pull request review, opening a discussion, answering a discussion, and making a commit. — [Profile contributions reference](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)
- Issues, PRs and discussions show up only if they were opened in a standalone repository, not a fork. — [Profile contributions reference](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)
- A commit counts only if **all** of these are true: the commit email is associated with your GitHub account; the commit was made in a standalone repository, not a fork; and the commit was made on the default branch or the `gh-pages` branch. **At least one** of these must also be true: you are a collaborator on the repo or a member of the org that owns it; you have forked the repo; or you have opened a pull request or issue in the repo. — [Profile contributions reference](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)
- "Commits must be made with an email address that is connected to your account on GitHub" (or your GitHub-provided `noreply` address). Generic addresses such as `jane@computer.local` can't be linked. If you remove an email or move it to another account, commits authored with it stop counting. — [Why are my contributions not showing up?](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-github-profile/managing-contribution-settings-on-your-profile/why-are-my-contributions-not-showing-up-on-my-profile)
- "Commits are only counted if they are made in the default branch or the `gh-pages` branch." Commits on other branches count once they are merged into the default branch. "Commits made in a fork will not count toward your contributions." To get credit, open a PR to the parent repo and have it merged. — [Why are my contributions not showing up?](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-github-profile/managing-contribution-settings-on-your-profile/why-are-my-contributions-not-showing-up-on-my-profile)
- Delay: "you may need to wait for up to 24 hours to see the contribution appear on your contributions graph." — [Why are my contributions not showing up?](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-github-profile/managing-contribution-settings-on-your-profile/why-are-my-contributions-not-showing-up-on-my-profile)
- Squashed or force-pushed history can leave stale counts. GitHub Support may be able to rebuild them. — [Why are my contributions not showing up?](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-github-profile/managing-contribution-settings-on-your-profile/why-are-my-contributions-not-showing-up-on-my-profile)
- Managed user accounts (EMU): only commits authored with the primary email registered with the identity provider can be linked. — [Why are my contributions not showing up?](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-github-profile/managing-contribution-settings-on-your-profile/why-are-my-contributions-not-showing-up-on-my-profile)
- Timestamps: commits use the time zone in the commit timestamp. **The profile uses the author date, while repositories use the commit (committer) date.** PRs and issues opened on the web use your browser's time zone. PRs and issues opened via the API use the timestamp or time zone supplied in the API call. — [Profile contributions reference](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)
- A concept page says "Contributions are timestamped according to Coordinated Universal Time (UTC) rather than your local time zone." — [Contributions on your profile](https://docs.github.com/en/account-and-profile/concepts/contributions-on-your-profile). This appears to conflict with the reference page's "time zone in the commit timestamp" rule. See Gaps.
- Rebased commits give credit to both the original commit authors and the person who rebased them. — [Profile contributions reference](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)
- GitHub limits how many issues, PRs and discussions it displays on the graph, so not all of them may appear. — [Profile contributions reference](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)
- If you merge personal accounts, issues, PRs and discussions are not re-attributed to the new account. — [Profile contributions reference](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)
- Organizations with SAML SSO: their activity doesn't appear on your own view of your profile without an active SSO session, and outside viewers see it anonymized. — [Contributions on your profile](https://docs.github.com/en/account-and-profile/concepts/contributions-on-your-profile)

### Inferences
- For a personal journal repo that you own: commit to `main` with an author email that is verified on your account (or your `ID+username@users.noreply.github.com` address). Each day with at least one such commit turns green.
- Because the profile uses the **author date**, you can backdate with `GIT_AUTHOR_DATE` or `--date`. That is exactly how graph-art tools such as gitfiti work. It is technically possible but dishonest. A no-backdating rule should be enforced in your own tooling, because GitHub doesn't prevent it.
- The "starred the repository" condition, which older advice and docs mentioned, was **not** on the current reference page. Treat it as no longer a qualifying condition. (I did not fetch an older doc version to confirm when it was removed.)
- Working on feature branches and squash-merging produces one green day per merge. The commits themselves are credited on their author dates once they reach the default branch, except with squash merges, where a single new commit is created.

### Gaps
- UTC vs. commit-timestamp time zone: the concept page says UTC, while the reference page says the commit's own time zone and author date are used. I couldn't settle which one decides how a late-night commit is bucketed into a day. Community reports (not verified here) suggest the graph is rendered in the viewer's or UTC days. Treat day boundaries near midnight as uncertain.
- I found no documentation of a per-day or per-year cap on counted *commits*. Older lore about a 1,000-commit cap per repo push was not confirmed.

## 2. Private repositories and the "private contributions" setting

### Takeaway
Commits in private repos follow the same rules. By default they don't appear publicly. If you turn on **Contribution settings, then Private contributions** (above the contribution calendar), viewers without access see only **anonymized daily counts**, not repo names or details.

### Cited Findings
- Steps: Your profile, then "Above the contribution calendar, click **Contribution settings**", then "Click **Private contributions** to show or hide private contributions on your profile." The setting's description is "Show anonymized activity from private and internal repositories." — [Manage visibility settings for private contributions and achievements](https://docs.github.com/en/account-and-profile/how-tos/contribution-settings/manage-visibility-settings-for-private-contributions-and-achievements)
- By default only public-repo activity is shown publicly. If you opt in to private contributions, "specific details of your activity in private repositories" are anonymized. — [Contributions on your profile](https://docs.github.com/en/account-and-profile/concepts/contributions-on-your-profile)
- If you publicize private contributions, people without access to those repos see only the number of contributions per day, not details. — [Profile contributions reference](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)
- The older UI was a checkbox, "Include private contributions on my profile," under profile settings. Current docs describe the Contribution settings dropdown instead. — [GHES 2.7 docs (historical)](https://docs.github.com/enterprise/2.7/user/articles/publicizing-or-hiding-your-private-contributions-on-your-profile)
- GitHub Enterprise Server contribution counts shared through GitHub Connect cover the past 90 days, update hourly, and are treated as private contributions that show only counts. — [Profile contributions reference](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)

### Inferences
- A **private** personal-knowledge repo, such as a "backup brain" of journal and decision notes, can keep the graph green without exposing note contents. You have to enable Private contributions. Viewers then see green squares but can't tell what the work was. That is honest about volume but carries no portfolio value.
- A **public** TIL or decision-log repo gives both green squares and inspectable evidence of real work, but every note must be safe to publish.

### Gaps
- The docs don't describe the exact visual a viewer sees for an anonymized private contribution. The reference page only says "number of contributions per day".

## 3. Bots, GitHub Actions, automation-pushed commits, and Co-authored-by

### Takeaway
Attribution follows the **commit author email**, not who pushed it. Commits authored as `github-actions[bot]` (email `41898282+github-actions[bot]@users.noreply.github.com`) are attributed to the bot, not to you. A commit authored with *your* linked email counts for you even if a workflow or script pushed it, subject to the usual branch and repo rules. Co-authored-by trailers with a linked email give the co-author credit too.

### Cited Findings
- Commits need an email linked to your account to count. — [Why are my contributions not showing up?](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-github-profile/managing-contribution-settings-on-your-profile/why-are-my-contributions-not-showing-up-on-my-profile)
- The docs say the graph includes "commits you've made or co-authored." — [Contributions on your profile](https://docs.github.com/en/account-and-profile/concepts/contributions-on-your-profile)
- Co-authored commits can be included in co-authors' profile contribution graphs and the repo's statistics. Each co-author needs their own `Co-authored-by: name <email>` trailer, using an email associated with their GitHub account (or their noreply address). — [Creating a commit with multiple authors](https://docs.github.com/en/pull-requests/committing-changes-to-your-project/creating-and-editing-commits/creating-a-commit-with-multiple-authors)
- A developer notes that committing as `github-actions[bot]` with `41898282+github-actions[bot]@users.noreply.github.com` is the way to avoid inflating users' commit counts from automated commits. They also say the identity is poorly documented by GitHub. — [DEV Community: Robo-committer](https://dev.to/davorg/robo-committer-for-automated-commits-2kba)
- Community example (Aug 2025): the accepted answer to "Automating commits to keep my contribution graph green" was a scheduled Actions workflow appending a timestamp to `log.txt` daily. Another reply noted that scheduled runs are "best effort" and that commits must use your verified email, and advised "A green wall looks nice, but it's better to automate something useful." No GitHub staff responded. — [GitHub Community Discussion #170848](https://github.com/orgs/community/discussions/170848)

### Inferences
- The fact that cron-commit bots work at all (third-party tools set the author to the user's email) confirms that attribution depends on the author email. The pusher or committer identity doesn't decide it.
- For a journal tool: if *you* approve a note and the tool commits it with your author identity at the current time, that is a commit you authored. If the tool adds content on its own (for example an auto-generated index or digest), author those commits as a bot identity or fold them into your approved commit, so the graph reflects only your own work.
- Co-authored-by trailers credit the people listed, so they should never be added for people who didn't contribute. A trailer for an AI assistant with a non-GitHub email doesn't affect your graph. Your own credit comes from the author field.

### Gaps
- No docs.github.com page explicitly states "commits by github-actions[bot] don't count for the triggering user." That conclusion is inferred from the email-linking rule plus community practice.
- No primary source confirms whether `git commit --allow-empty` commits count. The rules don't distinguish empty commits, and the bcanseco action reportedly pushes empty commits to fill graphs ([HackerNoon](https://hackernoon.com/developers-are-gaming-their-github-profiles)). So they count, which is exactly why they are padding.

## 4. Terms of Service / Acceptable Use: inauthentic activity and enforcement

### Takeaway
GitHub's Acceptable Use Policies ban "automated excessive bulk activity," "coordinated inauthentic activity," and "inauthentic interactions, such as fake accounts and automated inauthentic activity," plus rank abuse such as automated starring or following. I found **no explicit rule or published enforcement case about contribution-graph padding or graph art** on one's own repos. Enforcement is visible mainly against fake stars and fake accounts.

### Cited Findings
- AUP Section 4 ("Spam and Inauthentic Activity on GitHub") prohibits "automated excessive bulk activity and coordinated inauthentic activity," including "inauthentic interactions, such as fake accounts and automated inauthentic activity"; "rank abuse, such as automated starring or following"; activity "incentivized by (or incentivizes inauthentic engagement with) rewards such as cryptocurrency airdrops"; "creation of or participation in secondary markets for the purpose of the proliferation of inauthentic activity"; and "using our servers for any form of excessive automated bulk activity." — [GitHub Acceptable Use Policies](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies)
- Fake-star study, StarScout (CMU, Socket and NC State; accepted to ICSE 2026): about 6.0M suspected fake stars across 18,617 repos, July 2019 to Dec 2024. Flagged repos and accounts were deleted at rates up to about 90%, roughly 16 times the rate of random ones. Fake stars helped popularity only briefly (under about 2 months) and then hurt. — [arXiv 2412.13459](https://arxiv.org/pdf/2412.13459); [CMU News](https://www.cs.cmu.edu/news/2025/fake-github-stars); [EurekAlert](https://www.eurekalert.org/news-releases/1097085)
- An earlier version of the paper reported 4.5M fake stars, so the figures changed between versions. — [arXiv v1](https://arxiv.org/html/2412.13459v1)
- Graph-faking tools are popular and openly hosted on GitHub: gitfiti (about 8.3K stars, backdated commits drawing pixel art), github-activity-generator (about 3.7K, 0–20 commits per day), github-contribution-graph-action (about 223 stars, scheduled empty commits, reportedly used by 134 repos), github_painter (about 231). — [HackerNoon, Paolo Perrone, Dec 25 2025](https://hackernoon.com/developers-are-gaming-their-github-profiles)

### Inferences
- A low-volume cron committer in your own repo probably sits in a grey zone. It is "automated inauthentic activity" in spirit, but GitHub appears not to enforce against it; the tools stay hosted and no takedowns were found. The bigger risks are reputation (a reviewer spots a `log.txt` repo full of timestamp commits) and integrity, not account action. Very high-volume automation could trigger the "excessive automated bulk activity" clause.
- One commit per approved, meaningful note is not inauthentic. Each commit represents real human work at the time it is stamped.

### Gaps
- I found no GitHub statement, blog post or enforcement case specifically about contribution-graph art or auto-commit bots. GitHub's own response to the fake-star findings (as opposed to the observed deletion rates) wasn't found either.

## 5. How recruiters and reviewers perceive contribution graphs; what makes activity meaningful

### Takeaway
The sentiment is mixed and evidence-poor. Some recruiters glance at the graph and ask about gaps, but most practitioner commentary calls it a weak, easily gamed signal. Pinned repos with good READMEs, working demos, sensible commit history and real OSS PRs carry more weight. I found no rigorous recruiter survey.

### Cited Findings
- Recruiters reportedly glance at contribution graphs, treat green as "active" and gray as "suspicious," and the graph was "never meant to be a hiring signal." The article's "6 seconds per resume" figure is unsourced. — [HackerNoon, Dec 2025](https://hackernoon.com/developers-are-gaming-their-github-profiles)
- The github-contribution-graph-action README itself justifies the tool by saying recruiters may "prejudge you by your scarce contribution graph." — via [HackerNoon](https://hackernoon.com/developers-are-gaming-their-github-profiles)
- A hiring checklist advises recruiters care more about pinned repositories with clean READMEs, live demos, real functionality and sensible commit history than the graph, and advises against faking commits. — [Instahyre GitHub profile checklist](https://resources.instahyre.com/blog/github-profile-checklist/)
- Opinion pieces argue the graph is "meaningless" or "lying," citing private/enterprise work invisibility and easy faking. — [DEV: Your GitHub contribution graph means absolutely nothing](https://dev.to/sylwia-lask/your-github-contribution-graph-means-absolutely-nothing-and-heres-why-2kjc); [DEV: GitHub activity graphs are meaningless](https://dev.to/kendalmintcode/github-activity-graphs-are-meaningless-p0); [DEV: Your GitHub profile is lying about you](https://dev.to/yuvrajangadsingh/your-github-profile-is-lying-about-you-34a9)
- GitHub has added profile READMEs, pinned repos and achievements as richer ways to present a profile. — [HackerNoon](https://hackernoon.com/developers-are-gaming-their-github-profiles)

### Inferences
- A green graph backed by an inspectable repo, where clicking a day shows a real note or code change, is defensible in an interview. A green graph backed by `update log.txt` commits is a liability if anyone clicks.
- Commit message quality and content are what a reviewer actually sees when drilling in. The square color is just the entry point.

### Gaps
- No quantitative recruiter survey (for example from LinkedIn, Stack Overflow or a hiring platform) on contribution-graph weight was found. All perception evidence is practitioner opinion.

## 6. Practical honest patterns (TIL repos, dev journals, learning in public, OSS) and tying a journal tool to real commits

### Takeaway
Established honest patterns exist, most notably public TIL repos (jbranchaud/til, simonw/til and many copies) where each commit is a real learned note, often with Actions-generated indexes. A memory or journal tool can follow suit with rules like these: one commit per human-approved meaningful note, your author identity, current timestamp, no empty commits, no backdating, and bot identity for any purely generated artifacts.

### Cited Findings
- Simon Willison keeps public TILs in the `simonw/til` GitHub repo (site: til.simonwillison.net), started in April 2020. He uses GitHub Actions to auto-generate the README index and a SQLite-backed search engine, and argues Git "solves content versioning extremely effectively." — [Simon Willison, "Using a self-rewriting README powered by GitHub Actions to track TILs" (Apr 2020)](https://simonwillison.net/2020/Apr/20/self-rewriting-readme/); [til.simonwillison.net](https://til.simonwillison.net)
- His repo was inspired by `jbranchaud/til`, and many developers maintain public TIL repos inspired by it (for example robjwells/til, williln/til, ryancheley/til, Neamar/til). — [github.com/williln/til](https://github.com/williln/til); [github.com/robjwells/til](https://github.com/robjwells/til); [github.com/ryancheley/til](https://github.com/ryancheley/til)
- Remy Sharp published a step-by-step guide to replicating Simon's TIL setup. — [DEV: Setting up Simon's TIL](https://dev.to/remy/setting-up-simon-s-til-4o2e)
- Community advice: "it's better to automate something useful" than a green wall. — [GitHub Community Discussion #170848](https://github.com/orgs/community/discussions/170848)
- Issues, PRs, PR reviews and discussion answers in standalone repos all count, so contributions to others' projects show up even without commits there. — [Profile contributions reference](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)

### Inferences (recommended guardrails for a "backup brain" or journal-to-GitHub tool)
- **One commit per approved note.** Commit only after a human approves a note with real content: a decision record, TIL, or dev-journal entry with substance. Never commit on a timer.
- **No empty commits and no placeholder diffs.** Refuse `--allow-empty` and trivial timestamp or log appends.
- **No backdating.** Use the current time for both `GIT_AUTHOR_DATE` and `GIT_COMMITTER_DATE`. If a note documents a past decision, record the original date *inside* the note's front-matter, not in git dates.
- **Correct identity.** Author is you (verified email or noreply). Generated artifacts such as indexes, digests or search DBs are committed as `github-actions[bot]` so they don't count toward your graph. Alternatively, amend them into your approved commit.
- **Default branch.** Commit to `main` (or merge to it) so it counts. Don't create commits on side branches expecting credit.
- **Public vs. private.** Public repo gives portfolio value, but scrub secrets and personal info first. Private repo plus the "Private contributions" toggle gives anonymized green squares only.
- **Don't chase streaks.** Gaps on days without real work are honest. Weekly digest notes (a summary of the week's decisions) are a legitimate rhythm if they contain real synthesis.
- **Balance with real projects and OSS.** PRs, reviews and issues on others' repos count and carry more weight with reviewers than personal notes.

### Gaps
- I found no evidence that GitHub penalizes or labels journal-style repos. Whether reviewers discount "notes-only" green squares relative to code commits is opinion territory with no data.
