/* DemoClient — client data for Client Hub.
   Teamwork project: https://{TEAMWORK_SUBDOMAIN}.teamwork.com/app/projects/1579404
   Task IDs are real — links open the actual Teamwork record. */

window.MERIDIAN = {
  client: {
    name: 'DemoClient',
    tagline: 'Revenue intelligence for modern B2B sales teams',
    quarter: 'Q2 2026',
    asOf: '2026-04-22',
    engagementStart: '2025-11-10',
    monthlyBudgetHours: 50,
    slackChannel: '#ls-meridian',
    slackUrl: 'https://leanscale.slack.com/archives/ls-meridian',
    primaryContact: 'Morgan Ellis · VP Revenue Ops',
    primaryContactInitials: 'ME',
    executiveSponsor: 'Priya Raman · Chief Revenue Officer',
    teamworkProjectId: 1579404,
    teamworkProjectUrl: 'https://{TEAMWORK_SUBDOMAIN}.teamwork.com/app/projects/1579404',
  },

  team: [
    {
      id: 'kylee',
      teamworkUserId: 638027,
      name: 'Kylee-Wharton Ward',
      role: 'Go-to-Market Architect',
      initials: 'KW',
      email: 'kylee@leanscale.team',
      avatarColor: '#642585',
    },
    {
      id: 'izzy',
      teamworkUserId: 591361,
      name: 'Izzy Navin',
      role: 'Go-to-Market Engineer',
      initials: 'IN',
      email: 'you@yourcompany.com',
      avatarColor: '#301934',
    },
  ],

  meridianTeam: [
    { id: 'priya',   name: 'Priya Raman',   role: 'Chief Revenue Officer', initials: 'PR', avatarColor: '#301934', type: 'Executive Sponsor' },
    { id: 'morgan',  name: 'Morgan Ellis',  role: 'VP Revenue Operations', initials: 'ME', avatarColor: '#642585', type: 'Primary Contact' },
    { id: 'danah',   name: 'Dana Hill',     role: 'Sr. RevOps Manager',    initials: 'DH', avatarColor: '#595959', type: 'Day-to-Day Partner' },
    { id: 'jason',   name: 'Jason Park',    role: 'Head of Sales',         initials: 'JP', avatarColor: '#D9AFD0', type: 'Sales Stakeholder' },
  ],

  stats: {
    hoursMonthToDate: 9,
    hoursBudget: 50,
    tasksActive: 9,
    tasksWaitingOnYou: 2,
    tasksCompletedMTD: 4,
    tasksCompletedQTD: 13,
    tasksCompletedYTD: 19,
    projectsActive: 4,
    projectsCompletedMTD: 0,
    projectsCompletedYTD: 0,
    projectsCompletedAllTime: 1,
    avgWeeklyVelocity: 3,
    nextMilestone: {
      title: 'Lead Scoring — Production Cutover',
      date: '2026-04-28',
      project: 'Lead Scoring',
      teamworkUrl: 'https://{TEAMWORK_SUBDOMAIN}.teamwork.com/app/tasks/39654662',
    },
  },

  hoursByMonth: [
    { month: '2025-11', hours: 6,  budget: 50 },
    { month: '2025-12', hours: 7,  budget: 50 },
    { month: '2026-01', hours: 8,  budget: 50 },
    { month: '2026-02', hours: 13, budget: 50 },
    { month: '2026-03', hours: 18, budget: 50 },
    { month: '2026-04', hours: 9,  budget: 50, partial: true },
  ],

  hoursByCategory: [
    { category: 'Strategy & Discovery', hours: 17, color: '#642585' },
    { category: 'Build & Implementation', hours: 34, color: '#301934' },
    { category: 'Enablement & Training',   hours: 11, color: '#E8FFCF' },
    { category: 'Reporting & QBR',          hours: 7,  color: '#D9AFD0' },
    { category: 'Standups & Comms',         hours: 2,  color: '#595959' },
  ],

  projects: [
    {
      id: 'p-kickoff',
      name: 'Kickoff & Discovery',
      owner: 'Kylee-Wharton Ward',
      start: '2025-11-10',
      end: '2025-12-20',
      color: '#595959',
      status: 'complete',
      progress: 100,
      description: 'Engagement kickoff, stakeholder mapping, and initial priorities. Completed Q4 2025.',
      outputApp: null,
      outputNote: 'Foundational workstream — no app output.',
      milestones: [
        { date: '2025-11-12', label: 'Discovery call', taskId: 39654653 },
        { date: '2025-11-20', label: 'Stakeholder map', taskId: 39654654 },
        { date: '2025-12-20', label: 'Charter signed', taskId: 39654656 },
      ],
    },
    {
      id: 'p-lead-scoring',
      name: 'Lead Scoring',
      owner: 'Izzy Navin',
      start: '2026-01-15',
      end: '2026-04-28',
      color: '#642585',
      status: 'active',
      progress: 82,
      description: "Rebuild DemoClient's lead scoring model on updated ICP data — replacing the 2024 logic.",
      outputApp: { id: 'lead-scoring', icon: 'target', title: 'Lead Scoring & Proposal', href: '../apps/lead-scoring.html', desc: 'ICP scoring model + proposal outputs for your top 500 accounts.' },
      milestones: [
        { date: '2026-01-30', label: 'ICP data audit',    taskId: 39654657 },
        { date: '2026-04-18', label: 'Top 500 scored',    taskId: 39654658 },
        { date: '2026-04-25', label: 'Staging deploy',    taskId: 39654660 },
        { date: '2026-04-28', label: 'Production cutover', taskId: 39654662 },
      ],
    },
    {
      id: 'p-gtm-lifecycle',
      name: 'GTM Lifecycle Mapping',
      owner: 'Kylee-Wharton Ward',
      start: '2026-02-01',
      end: '2026-05-30',
      color: '#301934',
      status: 'active',
      progress: 58,
      description: "Define DemoClient's ideal GTM lifecycle — stages, ownership, SLAs — and align the RevOps stack behind it.",
      outputApp: { id: 'gtm-lifecycle', icon: 'workflow', title: 'GTM Lifecycle', href: '../apps/gtm-lifecycle.html', desc: 'Current + future-state customer lifecycle stages, ownership, and SLAs.' },
      milestones: [
        { date: '2026-02-15', label: 'Current-state workshop', taskId: 39654663 },
        { date: '2026-04-26', label: 'Future-state diagram',   taskId: 39654664 },
        { date: '2026-05-05', label: 'Rep enablement',         taskId: 39654665 },
      ],
    },
    {
      id: 'p-pipeline',
      name: 'Pipeline Review Automation',
      owner: 'Kylee-Wharton Ward',
      start: '2026-03-01',
      end: '2026-06-15',
      color: '#D9AFD0',
      status: 'active',
      progress: 30,
      description: "Move DemoClient's Monday pipeline review from a spreadsheet to an automated workflow with escalation paths.",
      outputApp: { id: 'forecasting', icon: 'clipboard-list', title: 'Forecasting Workbench', href: '../apps/forecasting.html', desc: 'Commit/Best/Pipeline forecast with plan-vs-actual by segment and rep.' },
      milestones: [
        { date: '2026-03-20', label: 'Process workshop',  taskId: 39654666 },
        { date: '2026-04-09', label: 'Coaching session',  taskId: 39654667 },
        { date: '2026-05-02', label: 'Slack alert live',  taskId: 39654669 },
      ],
    },
    {
      id: 'p-crm',
      name: 'CRM Data Hygiene',
      owner: 'Izzy Navin',
      start: '2026-04-01',
      end: '2026-05-15',
      color: '#E8FFCF',
      status: 'active',
      progress: 22,
      description: 'One-time cleanup of duplicate accounts, missing owners, and segment mislabels in Salesforce.',
      outputApp: { id: 'market-map', icon: 'map', title: 'Market Map (ICP)', href: '../apps/market-map.html', desc: 'Your Ideal Customer Profile scoring matrix across 3 segments.' },
      milestones: [
        { date: '2026-04-08', label: '142 duplicates resolved', taskId: 39654670 },
        { date: '2026-04-22', label: 'Audit report',           taskId: 39654671 },
      ],
    },
  ],

  tasksActive: [
    { id: 39654661, name: 'Review Lead Scoring model output with Priya', owner: 'Kylee-Wharton Ward', project: 'Lead Scoring', due: '2026-04-24', stage: 'In Progress' },
    { id: 39654660, name: 'Deploy scoring model to Salesforce staging',  owner: 'Izzy Navin',         project: 'Lead Scoring', due: '2026-04-25', stage: 'In Progress' },
    { id: 39654659, name: 'Build scoring model in Salesforce',           owner: 'Izzy Navin',         project: 'Lead Scoring', due: '2026-04-25', stage: 'In Progress' },
    { id: 39654664, name: 'Finalize GTM lifecycle future-state diagram', owner: 'Kylee-Wharton Ward', project: 'GTM Lifecycle Mapping', due: '2026-04-26', stage: 'In Progress' },
    { id: 39654671, name: 'CRM audit — run duplicate detection report', owner: 'Izzy Navin',         project: 'CRM Data Hygiene', due: '2026-04-22', stage: 'In Progress' },
    { id: 39654662, name: 'Production cutover',                          owner: 'Izzy Navin',         project: 'Lead Scoring', due: '2026-04-28', stage: 'On Deck' },
    { id: 39654668, name: 'Draft pipeline review automation spec',       owner: 'Kylee-Wharton Ward', project: 'Pipeline Review Automation', due: '2026-04-29', stage: 'On Deck' },
    { id: 39654669, name: 'Build Slack alert for stalled opportunities', owner: 'Izzy Navin',         project: 'Pipeline Review Automation', due: '2026-05-02', stage: 'On Deck' },
    { id: 39654665, name: 'Rep enablement session for new lifecycle stages', owner: 'Kylee-Wharton Ward', project: 'GTM Lifecycle Mapping', due: '2026-05-05', stage: 'On Deck' },
    { id: 39654674, name: 'Weekly standup — Apr 22',                      owner: 'Kylee-Wharton Ward', project: 'Standups & Communication', due: '2026-04-22', stage: 'Waiting on Customer', customerWaiting: 'Priya Raman' },
    { id: 39654675, name: 'Confirm Q2 territory rebalance scope',        owner: 'Kylee-Wharton Ward', project: 'Standups & Communication', due: '2026-04-23', stage: 'Waiting on Customer', customerWaiting: 'Morgan Ellis' },
  ],

  tasksCompletedRecent: [
    { id: 39654658, name: 'Scored top 500 accounts against new ICP model', owner: 'Izzy Navin',         project: 'Lead Scoring',               completed: '2026-04-18', hours: 12 },
    { id: 39654673, name: 'Delivered Q1 QBR presentation',                  owner: 'Kylee-Wharton Ward', project: 'Standups & Communication',   completed: '2026-04-11', hours: 4 },
    { id: 39654667, name: 'Rep coaching session on forecast hygiene',       owner: 'Kylee-Wharton Ward', project: 'Pipeline Review Automation', completed: '2026-04-09', hours: 2 },
    { id: 39654670, name: 'Resolved 142 duplicate accounts in Salesforce',  owner: 'Izzy Navin',         project: 'CRM Data Hygiene',           completed: '2026-04-08', hours: 6 },
    { id: 39654666, name: 'Pipeline review process workshop',               owner: 'Kylee-Wharton Ward', project: 'Pipeline Review Automation', completed: '2026-03-20', hours: 4 },
    { id: 39654663, name: 'Current-state lifecycle workshop',               owner: 'Kylee-Wharton Ward', project: 'GTM Lifecycle Mapping',      completed: '2026-02-15', hours: 5 },
    { id: 39654657, name: 'ICP data audit',                                 owner: 'Izzy Navin',         project: 'Lead Scoring',               completed: '2026-01-30', hours: 8 },
  ],

  activity: [
    { icon: 'check-circle-2', text: '<b>Izzy Navin</b> completed <a href="https://{TEAMWORK_SUBDOMAIN}.teamwork.com/app/tasks/39654658" target="_blank">Scored top 500 accounts against new ICP model</a>', time: '4 days ago' },
    { icon: 'file-check-2',   text: '<b>Kylee-Wharton Ward</b> published the <a href="./apps/qbr.html">Q1 2026 Quarterly Business Review</a>', time: '11 days ago' },
    { icon: 'flag',           text: '<b>Milestone reached:</b> Lead Scoring staging deployment', time: '1 week ago' },
    { icon: 'message-square', text: '<b>Morgan Ellis</b> left feedback on the Pipeline Review Automation spec', time: '1 week ago' },
    { icon: 'rocket',         text: '<b>Project started:</b> CRM Data Hygiene', time: '3 weeks ago' },
  ],

  // Apps list kept for Home quick-access + existing apps pages.
  // Each app is the output of a project; the canonical list is in projects[].outputApp.
  apps: [
    { id: 'qbr',              icon: 'bar-chart-3',      title: 'Quarterly Business Review', desc: 'Your Q1 2026 recap: wins, hours, velocity, and the Q2 roadmap.',                href: './apps/qbr.html',             status: 'Updated Apr 11', tag: 'Updated' },
    { id: 'gtm-lifecycle',    icon: 'workflow',         title: 'GTM Lifecycle',             desc: 'Your current + future-state customer lifecycle stages, ownership, and SLAs.', href: './apps/gtm-lifecycle.html',   status: 'In Progress',     tag: 'Active' },
    { id: 'lead-scoring',     icon: 'target',           title: 'Lead Scoring & Proposal',   desc: 'ICP scoring model + proposal outputs for your top 500 accounts.',              href: './apps/lead-scoring.html',    status: 'Live Apr 28',     tag: 'New' },
    { id: 'market-map',       icon: 'map',              title: 'Market Map (ICP)',          desc: 'Your Ideal Customer Profile scoring matrix across 3 segments.',               href: './apps/market-map.html',      status: 'Updated Mar 20',  tag: '' },
    { id: 'growth-model',     icon: 'trending-up',      title: 'Growth Model',               desc: 'Sales capacity, marketing channels, CS headcount, and spend plan for 2026.',  href: './apps/growth-model.html',    status: 'Live',            tag: '' },
    { id: 'territory-design', icon: 'compass',          title: 'Territory Design',           desc: 'Rep coverage model, territory assignments, and rules of engagement.',         href: './apps/territory-design.html', status: 'Draft',           tag: '' },
    { id: 'forecasting',      icon: 'clipboard-list',   title: 'Forecasting Workbench',      desc: 'Commit/Best/Pipeline forecast with plan-vs-actual by segment and rep.',       href: './apps/forecasting.html',     status: 'Coming Q2',       tag: 'Coming Soon' },
    { id: 'playbooks',        icon: 'book-open',        title: 'Playbooks Library',          desc: 'Best-practice GTM plays your team can run — outbound, expansion, renewal.',   href: './apps/playbooks.html',       status: 'Coming Q2',       tag: 'Coming Soon' },
  ],

  requestsRecent: [
    { id: 'r1', title: 'Can we add a board-deck view to the QBR?',                  status: 'In Progress', from: 'Priya Raman',    date: '2026-04-18', thread: 3 },
    { id: 'r2', title: 'Need the lead scoring explanation in plain English for reps', status: 'Resolved',    from: 'Morgan Ellis',   date: '2026-04-12', thread: 5 },
    { id: 'r3', title: 'Request: slack digest of weekly win summary',               status: 'New',         from: 'Priya Raman',    date: '2026-04-21', thread: 1 },
  ],

  teamworkTaskUrl: (id) => `https://{TEAMWORK_SUBDOMAIN}.teamwork.com/app/tasks/${id}`,
};
