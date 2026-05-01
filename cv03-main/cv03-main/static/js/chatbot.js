/**
 * CampusVote – Built-in Chatbot
 * Rule-based, no external API needed.
 * Answers questions about the CampusVote platform.
 */
(function () {
  'use strict';

  /* ══════════════════════════════════════════════════════════════
     KNOWLEDGE BASE
     Each entry: { patterns: [regex...], answer: string | fn }
  ══════════════════════════════════════════════════════════════ */
  const KB = [
    /* ── Greetings ── */
    {
      patterns: [/^(hi|hello|hey|howdy|sup|good\s*(morning|afternoon|evening))/i],
      answer: "👋 Hello! I'm the CampusVote assistant. Ask me anything about elections, voting, nominations, registration, or how the platform works!"
    },
    {
      patterns: [/\b(who are you|what are you|your name|introduce yourself)\b/i],
      answer: "🤖 I'm the CampusVote chatbot! I can help you understand how the platform works — elections, voting, nominations, registration, results, and more. What would you like to know?"
    },

    /* ── What is CampusVote ── */
    {
      patterns: [/\b(what is|about|explain|tell me about)\b.*\b(campusvote|this (site|platform|app|website))\b/i,
                 /\b(campusvote|this (site|platform|app|website))\b.*\b(what|about|explain)\b/i],
      answer: "🗳️ <b>CampusVote</b> is a secure digital election platform for campus student council elections. It lets students vote online, apply for nominations, and view real-time results — all from any device. Admins and class teachers manage elections, approve nominations, and publish results."
    },

    /* ── Registration ── */
    {
      patterns: [/\b(how (do i|to|can i)|register|sign up|create account|new account)\b/i],
      answer: "📝 <b>How to Register:</b><br>1. Go to the <b>Login</b> page<br>2. Click the <b>Register</b> button (Student or Teacher tab)<br>3. Enter your email — an <b>OTP</b> will be sent to verify it<br>4. Enter the 6-digit OTP<br>5. Fill in your details and create a password<br><br>Your email must be verified before you can complete registration."
    },

    /* ── Login ── */
    {
      patterns: [/\b(how (do i|to|can i)|login|log in|sign in|access)\b.*\b(account|dashboard|portal)\b/i,
                 /\b(login|log in|sign in)\b/i],
      answer: "🔐 <b>How to Login:</b><br>• <b>Students/Admin:</b> Use your <b>Roll Number</b> + password on the Student or Admin tab<br>• <b>Teachers:</b> Use your <b>Teacher ID</b> + password on the Teacher tab<br><br>Forgot your password? Click <b>'Forgot password?'</b> on the login page to reset it via OTP."
    },

    /* ── Forgot password ── */
    {
      patterns: [/\b(forgot|reset|change|recover)\b.*\b(password|pass)\b/i,
                 /\b(password)\b.*\b(forgot|reset|change|recover)\b/i],
      answer: "🔑 <b>Reset Your Password:</b><br>1. Go to the Login page<br>2. Click <b>'Forgot password?'</b><br>3. Enter your registered email<br>4. Enter the 6-digit OTP sent to your email<br>5. Set a new password<br><br>The OTP expires in 5 minutes."
    },

    /* ── OTP ── */
    {
      patterns: [/\b(otp|one.time.password|verification code|verify email)\b/i],
      answer: "📧 <b>OTP (One-Time Password):</b><br>CampusVote uses OTPs for:<br>• <b>Registration</b> — to verify your email before creating an account<br>• <b>Password Reset</b> — to confirm your identity<br><br>OTPs are sent to your registered email and expire in 5–10 minutes. Check your spam folder if you don't see it."
    },

    /* ── Voting ── */
    {
      patterns: [/\b(how (do i|to|can i)|cast|submit|give)\b.*\b(vote|voting)\b/i,
                 /\b(vote|voting)\b.*\b(how|process|work)\b/i],
      answer: "🗳️ <b>How to Vote:</b><br>1. Log in to your <b>Student Dashboard</b><br>2. Find an active election with a <b>'Vote Now'</b> button<br>3. Browse candidates for each position<br>4. Click <b>'Vote'</b> on your chosen candidate<br>5. Confirm your vote<br><br>⚠️ You can only vote <b>once per position</b> per election. Votes cannot be changed after submission."
    },
    {
      patterns: [/\b(can i (change|undo|edit|revoke)|change my vote|undo vote)\b/i],
      answer: "❌ <b>Votes cannot be changed</b> once submitted. This ensures election integrity. Please review your choice carefully before confirming."
    },
    {
      patterns: [/\b(when (can i|is|does)|voting (open|start|begin|period|window|time))\b/i],
      answer: "⏰ Voting opens and closes on the dates set by the admin for each election. You can see the voting period on your <b>Student Dashboard</b> under each election card. A countdown timer shows when voting opens if it hasn't started yet."
    },

    /* ── Elections ── */
    {
      patterns: [/\b(types? of election|election categor|central election|cr election|class election)\b/i],
      answer: "🏛️ <b>Election Types:</b><br>• <b>Central Elections</b> — Campus-wide elections for positions like President, Vice President, Secretary, Treasurer, and Joint Secretary<br>• <b>CR Elections</b> — Class Representative elections managed by your class teacher for positions CR1 and CR2"
    },
    {
      patterns: [/\b(what (positions?|roles?)|positions? available|run for|candidate for)\b/i],
      answer: "🎖️ <b>Available Positions:</b><br><b>Central Elections:</b> President, Vice President, Secretary, Treasurer, Joint Secretary<br><b>CR Elections:</b> CR1, CR2"
    },
    {
      patterns: [/\b(election (status|active|closed|result)|active election)\b/i],
      answer: "📊 Election statuses:<br>• 🟢 <b>Active</b> — Election is ongoing<br>• 🔴 <b>Closed</b> — Voting has ended<br>• ⏳ <b>Awaiting Results</b> — Closed but results not yet published<br><br>Check your dashboard for current election status."
    },

    /* ── Nominations ── */
    {
      patterns: [/\b(how (do i|to|can i)|apply|submit|self.nominate)\b.*\b(nomination|nominate|candidate)\b/i,
                 /\b(nomination|nominate)\b.*\b(how|apply|process)\b/i],
      answer: "📋 <b>How to Apply for a Nomination:</b><br>1. Log in to your Student Dashboard<br>2. Click <b>'+ Apply Nomination'</b> in the navbar<br>3. Select the election and position<br>4. Upload a profile photo (optional)<br>5. Write your <b>manifesto</b> (required)<br>6. Add achievements and certificates (optional)<br>7. Upload a campaign video (optional, max 50MB)<br>8. Click <b>Submit Application</b><br><br>Your nomination goes to the admin for approval."
    },
    {
      patterns: [/\b(nomination (status|approved|rejected|pending)|check.*nomination)\b/i],
      answer: "📌 <b>Check Nomination Status:</b><br>Go to <b>My Nominations</b> from your dashboard or navbar. Statuses are:<br>• ⏳ <b>Pending</b> — Awaiting admin review<br>• ✅ <b>Approved</b> — You're a candidate!<br>• ❌ <b>Rejected</b> — Not approved (reason shown)<br><br>You'll see the rejection reason if your nomination was declined."
    },
    {
      patterns: [/\b(withdraw|withdrawal|cancel.*nomination|remove.*nomination)\b/i],
      answer: "↩️ <b>Withdrawing a Nomination:</b><br>1. Go to <b>My Nominations</b><br>2. Click <b>'Request Withdrawal'</b> on the nomination<br>3. Provide a reason (optional)<br>4. Submit — the admin will review your request<br><br>Withdrawal requests can only be made before the election ends."
    },
    {
      patterns: [/\b(nomination (window|period|open|deadline|when))\b/i],
      answer: "📅 The nomination window is set by the admin for each election. You can only apply during the open nomination period. Check the election dates on your dashboard or look for the deadline timer in the navbar."
    },

    /* ── Results ── */
    {
      patterns: [/\b(result|winner|who won|election outcome)\b/i],
      answer: "📊 <b>Election Results:</b><br>Results are published after the <b>Result Declaration Date</b> set by the admin. Once published:<br>• Click <b>'📊 Results'</b> on any election card<br>• See animated bar charts showing vote counts<br>• Winners are highlighted with a trophy 🏆<br><br>Results are visible to all students."
    },

    /* ── Roles ── */
    {
      patterns: [/\b(user roles?|types? of (user|account)|student.*teacher.*admin|who can)\b/i],
      answer: "👥 <b>User Roles on CampusVote:</b><br>• 🎓 <b>Student</b> — Vote, nominate, view results<br>• 📚 <b>Class Teacher</b> — Create and manage CR elections for their class<br>• 🛡️ <b>Admin</b> — Full control: create elections, approve nominations, publish results, view analytics"
    },
    {
      patterns: [/\b(admin|administrator)\b.*\b(do|role|access|control|manage)\b/i,
                 /\b(what (can|does) (admin|administrator))\b/i],
      answer: "🛡️ <b>Admin Capabilities:</b><br>• Create and manage central elections<br>• Set nomination and voting periods<br>• Approve or reject nominations<br>• Publish election results<br>• View analytics and participation stats<br>• Manage all students and teachers"
    },
    {
      patterns: [/\b(teacher|class teacher)\b.*\b(do|role|access|manage)\b/i,
                 /\b(what (can|does) (teacher|class teacher))\b/i],
      answer: "📚 <b>Class Teacher Capabilities:</b><br>• Create CR (Class Representative) elections for their assigned class<br>• Set nomination and voting dates<br>• Approve or reject CR nominations<br>• Publish CR election results<br>• View candidates and manage the election lifecycle"
    },

    /* ── Dashboard ── */
    {
      patterns: [/\b(dashboard|home page after login|my page)\b/i],
      answer: "🏠 <b>Your Dashboard:</b><br>After logging in, you'll see:<br>• 📊 Stats (total elections, votes cast, participation %)<br>• 🏛️ Central Elections with voting status<br>• 🎓 CR Elections for your class<br>• ⏰ Deadline timer in the navbar showing upcoming deadlines<br><br>Each election card shows your voting status and available actions."
    },

    /* ── Campaign video ── */
    {
      patterns: [/\b(campaign video|upload video|video nomination)\b/i],
      answer: "🎬 <b>Campaign Video:</b><br>When applying for a nomination, you can upload a short campaign video to introduce yourself to voters.<br>• Accepted formats: <b>MP4, MOV, WEBM</b><br>• Maximum size: <b>50 MB</b><br>• Drag & drop or browse to upload<br><br>Voters can watch your video on the voting page."
    },

    /* ── Dark mode ── */
    {
      patterns: [/\b(dark mode|light mode|theme|night mode|toggle theme)\b/i],
      answer: "🌙 <b>Dark / Light Mode:</b><br>Click the <b>🌙 / ☀️ button</b> in the bottom-right corner of any page to toggle between dark and light mode. Your preference is saved automatically and remembered across pages."
    },

    /* ── Deadline timer ── */
    {
      patterns: [/\b(deadline timer|countdown|timer in navbar|election deadline)\b/i],
      answer: "⏰ <b>Deadline Timer:</b><br>The timer in the top-right of your dashboard navbar shows the nearest upcoming election deadline (nomination start/end, voting start/end, or results date).<br>• 🔵 Blue — more than 24 hours away<br>• 🟡 Amber — within 24 hours<br>• 🔴 Red pulsing — within 1 hour<br><br>If there are multiple deadlines, it rotates through them every 6 seconds."
    },

    /* ── Security / Privacy ── */
    {
      patterns: [/\b(secure|security|safe|privacy|anonymous|secret ballot)\b/i],
      answer: "🔒 <b>Security & Privacy:</b><br>• Votes are <b>anonymous</b> — no one can see who you voted for<br>• Each student can only vote <b>once per position</b><br>• Passwords are <b>hashed</b> and never stored in plain text<br>• Email OTP verification prevents fake accounts<br>• Sessions are secured with Flask's built-in session management"
    },

    /* ── Contact / Support ── */
    {
      patterns: [/\b(contact|support|help|problem|issue|bug|report)\b/i],
      answer: "📬 <b>Need Help?</b><br>• Contact your <b>class teacher</b> for CR election issues<br>• Contact the <b>admin</b> for central election issues<br>• For technical problems, reach out to the platform administrator<br><br>You can also use the <b>Forgot Password</b> flow if you're locked out of your account."
    },

    /* ── Certificates ── */
    {
      patterns: [/\b(certificate|proof|document|upload.*cert)\b/i],
      answer: "📄 <b>Certificates & Documents:</b><br>When applying for a nomination, you can upload supporting certificates or proof documents (PDF, PNG, JPG). These are optional but help strengthen your application. Admins can view them when reviewing your nomination."
    },

    /* ── Manifesto ── */
    {
      patterns: [/\b(manifesto|vision|goals|why vote for)\b/i],
      answer: "📝 <b>Manifesto:</b><br>Your manifesto is a required part of your nomination. It's your chance to tell voters:<br>• Why you're running<br>• What changes you want to make<br>• Your goals for the position<br><br>Write clearly and convincingly — voters read it before deciding!"
    },

    /* ── Teacher registration ── */
    {
      patterns: [/\b(teacher (register|registration|sign up|create account))\b/i,
                 /\b(register.*teacher|how.*teacher.*register)\b/i],
      answer: "📚 <b>Teacher Registration:</b><br>1. Go to the Login page → Teacher tab → click Register<br>2. Enter your email and verify with OTP<br>3. Fill in: Teacher ID (e.g. CSE-A-01), Full Name, Department, Assigned Class, Password<br><br>⚠️ Each class can only have <b>one teacher</b>. Your Teacher ID is your login credential."
    },

    /* ── Comparison ── */
    {
      patterns: [/\b(compare|comparison|side by side|compare candidates)\b/i],
      answer: "⚖️ <b>Candidate Comparison:</b><br>On the voting page, you can select multiple candidates running for the same position and click <b>'Compare Selected'</b> to see them side-by-side — their manifesto, achievements, and details."
    },

    /* ── Analytics ── */
    {
      patterns: [/\b(analytics|statistics|stats|participation|turnout)\b/i],
      answer: "📈 <b>Analytics:</b><br>Admins can view detailed analytics for each election including:<br>• Vote counts per candidate and position<br>• Participation rates by department/class<br>• Turnout statistics<br><br>Access via Admin Dashboard → election → View Analytics."
    },

    /* ── Fallback ── */
    {
      patterns: [/thank(s| you)/i],
      answer: "😊 You're welcome! Let me know if you have any other questions about CampusVote."
    },
    {
      patterns: [/bye|goodbye|see you|take care/i],
      answer: "👋 Goodbye! Good luck with your elections on CampusVote!"
    }
  ];

  /* ── Suggested quick questions ── */
  const SUGGESTIONS = [
    "How do I register?",
    "How do I vote?",
    "How to apply for nomination?",
    "How to reset my password?",
    "What are the election types?",
    "How to check nomination status?",
    "What positions can I run for?",
    "How do results work?"
  ];

  /* ══════════════════════════════════════════════════════════════
     RESPONSE ENGINE
  ══════════════════════════════════════════════════════════════ */
  function getResponse(input) {
    const text = input.trim();
    if (!text) return null;

    for (const entry of KB) {
      for (const pattern of entry.patterns) {
        if (pattern.test(text)) {
          return typeof entry.answer === 'function' ? entry.answer(text) : entry.answer;
        }
      }
    }

    // Fuzzy keyword fallback
    const lower = text.toLowerCase();
    if (lower.includes('vote') || lower.includes('voting'))
      return getResponse('how do i vote');
    if (lower.includes('nominat'))
      return getResponse('how do i apply for nomination');
    if (lower.includes('register') || lower.includes('sign up'))
      return getResponse('how do i register');
    if (lower.includes('login') || lower.includes('log in'))
      return getResponse('how do i login');
    if (lower.includes('result') || lower.includes('winner'))
      return getResponse('results');
    if (lower.includes('password'))
      return getResponse('forgot password');
    if (lower.includes('election'))
      return getResponse('types of election');
    if (lower.includes('teacher'))
      return getResponse('what can teacher do');
    if (lower.includes('admin'))
      return getResponse('what can admin do');

    return "🤔 I'm not sure about that. Try asking about:<br>• <b>Voting</b> — how to cast a vote<br>• <b>Nominations</b> — how to apply<br>• <b>Registration</b> — how to create an account<br>• <b>Results</b> — how to view winners<br>• <b>Password reset</b> — how to recover access<br><br>Or click one of the suggestions below!";
  }

  /* ══════════════════════════════════════════════════════════════
     UI BUILDER
  ══════════════════════════════════════════════════════════════ */
  function buildUI() {
    if (document.getElementById('cvChatbot')) return;

    const wrapper = document.createElement('div');
    wrapper.id = 'cvChatbot';
    wrapper.innerHTML = `
      <!-- Toggle button -->
      <button id="cvChatBtn" aria-label="Open CampusVote assistant" title="Ask CampusVote Assistant">
        <span id="cvChatBtnIcon">💬</span>
        <span class="cv-chat-badge" id="cvChatBadge">1</span>
      </button>

      <!-- Chat window -->
      <div id="cvChatWindow" role="dialog" aria-label="CampusVote Assistant" aria-hidden="true">
        <!-- Header -->
        <div class="cv-chat-header">
          <div class="cv-chat-header-left">
            <div class="cv-chat-avatar">🗳️</div>
            <div>
              <div class="cv-chat-title">CampusVote Assistant</div>
              <div class="cv-chat-status"><span class="cv-status-dot"></span> Online</div>
            </div>
          </div>
          <button class="cv-chat-close" id="cvChatClose" aria-label="Close chat">✕</button>
        </div>

        <!-- Messages -->
        <div class="cv-chat-messages" id="cvChatMessages"></div>

        <!-- Suggestions -->
        <div class="cv-chat-suggestions" id="cvChatSuggestions"></div>

        <!-- Input -->
        <div class="cv-chat-input-row">
          <input type="text" id="cvChatInput" placeholder="Ask me anything…" autocomplete="off" maxlength="200">
          <button id="cvChatSend" aria-label="Send">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
          </button>
        </div>
      </div>
    `;
    document.body.appendChild(wrapper);
  }

  /* ══════════════════════════════════════════════════════════════
     CHAT LOGIC
  ══════════════════════════════════════════════════════════════ */
  let isOpen = false;
  let badgeDismissed = false;

  function openChat() {
    isOpen = true;
    const win = document.getElementById('cvChatWindow');
    const btn = document.getElementById('cvChatBtn');
    const badge = document.getElementById('cvChatBadge');
    win.classList.add('cv-chat-open');
    win.setAttribute('aria-hidden', 'false');
    btn.classList.add('cv-btn-active');
    document.getElementById('cvChatBtnIcon').textContent = '✕';
    badge.style.display = 'none';
    badgeDismissed = true;
    setTimeout(() => document.getElementById('cvChatInput').focus(), 300);
  }

  function closeChat() {
    isOpen = false;
    const win = document.getElementById('cvChatWindow');
    const btn = document.getElementById('cvChatBtn');
    win.classList.remove('cv-chat-open');
    win.setAttribute('aria-hidden', 'true');
    btn.classList.remove('cv-btn-active');
    document.getElementById('cvChatBtnIcon').textContent = '💬';
  }

  function addMessage(text, sender) {
    const msgs = document.getElementById('cvChatMessages');
    const row = document.createElement('div');
    row.className = 'cv-msg-row cv-msg-' + sender;

    const bubble = document.createElement('div');
    bubble.className = 'cv-msg-bubble';
    bubble.innerHTML = text;

    row.appendChild(bubble);
    msgs.appendChild(row);
    msgs.scrollTop = msgs.scrollHeight;
  }

  function showTyping() {
    const msgs = document.getElementById('cvChatMessages');
    const row = document.createElement('div');
    row.className = 'cv-msg-row cv-msg-bot';
    row.id = 'cvTypingIndicator';
    row.innerHTML = '<div class="cv-msg-bubble cv-typing"><span></span><span></span><span></span></div>';
    msgs.appendChild(row);
    msgs.scrollTop = msgs.scrollHeight;
  }

  function removeTyping() {
    const el = document.getElementById('cvTypingIndicator');
    if (el) el.remove();
  }

  function sendMessage(text) {
    const input = text || document.getElementById('cvChatInput').value.trim();
    if (!input) return;
    document.getElementById('cvChatInput').value = '';

    // Hide suggestions after first message
    document.getElementById('cvChatSuggestions').style.display = 'none';

    addMessage(input, 'user');
    showTyping();

    setTimeout(() => {
      removeTyping();
      const reply = getResponse(input);
      addMessage(reply, 'bot');
    }, 600 + Math.random() * 400);
  }

  function buildSuggestions() {
    const container = document.getElementById('cvChatSuggestions');
    SUGGESTIONS.forEach(q => {
      const chip = document.createElement('button');
      chip.className = 'cv-suggestion-chip';
      chip.textContent = q;
      chip.addEventListener('click', () => sendMessage(q));
      container.appendChild(chip);
    });
  }

  function showWelcome() {
    setTimeout(() => {
      addMessage("👋 Hi! I'm the <b>CampusVote Assistant</b>. I can help you with voting, nominations, registration, results, and more.<br><br>What would you like to know?", 'bot');
    }, 300);
  }

  /* ══════════════════════════════════════════════════════════════
     INIT
  ══════════════════════════════════════════════════════════════ */
  function init() {
    buildUI();
    showWelcome();
    buildSuggestions();

    document.getElementById('cvChatBtn').addEventListener('click', () => {
      isOpen ? closeChat() : openChat();
    });
    document.getElementById('cvChatClose').addEventListener('click', closeChat);

    document.getElementById('cvChatSend').addEventListener('click', () => sendMessage());

    document.getElementById('cvChatInput').addEventListener('keydown', (e) => {
      if (e.key === 'Enter') sendMessage();
    });

    // Close on Escape
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && isOpen) closeChat();
    });

    // Badge disabled — no notification dot

  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
