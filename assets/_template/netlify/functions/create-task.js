// POST /.netlify/functions/create-task
// Creates a real Teamwork task in the DemoClient project when the Requests form
// is submitted. API key lives in Netlify env (TEAMWORK_API_KEY), never reaches
// the browser.

const TEAMWORK_SUBDOMAIN = process.env.TEAMWORK_SUBDOMAIN || 'your-subdomain';
const MERIDIAN_PROJECT_ID = 1579404;

// Map requestType → target task list.
const TASKLIST_BY_TYPE = {
  'new-app':      4119024,   // Standups & Communication (catch-all for new requests)
  'feedback':     4119024,
  'question':     4119024,
  'broken':       4119024,
  'scope':        4119024,
};

// Map priority → stage.
const STAGE_BY_PRIORITY = {
  whenever:     9748,        // On Deck
  thisweek:     9749,        // In Progress
  urgent:       9749,        // In Progress
};

// Izzy is the default assignee for incoming requests.
const DEFAULT_ASSIGNEE = 591361;

exports.handler = async (event) => {
  if (event.httpMethod !== 'POST') {
    return { statusCode: 405, body: JSON.stringify({ error: 'Method not allowed' }) };
  }

  const apiKey = process.env.TEAMWORK_API_KEY;
  if (!apiKey) {
    return {
      statusCode: 500,
      body: JSON.stringify({ error: 'TEAMWORK_API_KEY not configured on this deployment.' }),
    };
  }

  let body;
  try { body = JSON.parse(event.body || '{}'); } catch { body = {}; }

  const { subject, details, requestType = 'question', project, priority = 'thisweek', from = 'Hub request' } = body;
  if (!subject) {
    return { statusCode: 400, body: JSON.stringify({ error: 'Missing subject' }) };
  }

  const tasklistId = TASKLIST_BY_TYPE[requestType] || TASKLIST_BY_TYPE.question;

  // Today + 7 days for default due date
  const today = new Date();
  const due = new Date(today);
  due.setDate(today.getDate() + (priority === 'urgent' ? 2 : 7));
  const fmt = (d) => d.toISOString().slice(0, 10).replace(/-/g, '');

  const taskContent = `[Hub Request] ${subject}`;
  const taskDescription = [
    `**From:** ${from}`,
    `**Type:** ${requestType}`,
    `**Project:** ${project || '—'}`,
    `**Priority:** ${priority}`,
    '',
    '---',
    '',
    details || '(no additional details)',
    '',
    '---',
    '_Created from Client Hub → Requests page._',
  ].join('\n');

  const taskPayload = {
    task: {
      content: taskContent,
      description: taskDescription,
      'responsible-party-id': String(DEFAULT_ASSIGNEE),
      'start-date': fmt(today),
      'due-date': fmt(due),
      priority: priority === 'urgent' ? 'high' : 'normal',
    },
  };

  const authHeader = 'Basic ' + Buffer.from(`${apiKey}:x`).toString('base64');

  try {
    // Create task
    const createRes = await fetch(
      `https://${TEAMWORK_SUBDOMAIN}.teamwork.com/tasklists/${tasklistId}/tasks.json`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: authHeader },
        body: JSON.stringify(taskPayload),
      }
    );
    const createJson = await createRes.json();
    if (!createRes.ok || !createJson.id) {
      return {
        statusCode: 502,
        body: JSON.stringify({ error: 'Teamwork task creation failed', teamwork: createJson }),
      };
    }
    const taskId = createJson.id;

    // Move to stage
    const stageId = STAGE_BY_PRIORITY[priority] || STAGE_BY_PRIORITY.thisweek;
    await fetch(
      `https://${TEAMWORK_SUBDOMAIN}.teamwork.com/projects/api/v3/workflows/2494/stages/${stageId}/tasks.json`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: authHeader },
        body: JSON.stringify({ taskIds: [Number(taskId)] }),
      }
    );

    return {
      statusCode: 200,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        success: true,
        taskId,
        teamworkUrl: `https://${TEAMWORK_SUBDOMAIN}.teamwork.com/app/tasks/${taskId}`,
        tasklistId,
        assignedTo: DEFAULT_ASSIGNEE,
      }),
    };
  } catch (err) {
    return {
      statusCode: 500,
      body: JSON.stringify({ error: String(err) }),
    };
  }
};
