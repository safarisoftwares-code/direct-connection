// ============================================
// SAFARI AI AGENT - Integration for BOSS & WATU WA MKONO
// ============================================

// Configuration
let AI_CONFIG = {
    endpoint: 'https://safari-ai-agent.onrender.com/ask',
    apiKey: '',
    fallbackMessage: "I'm currently offline. Please contact admin at safarisoftwares@gmail.com for assistance."
};

// Fetch API key from backend
async function fetchApiKey() {
    try {
        const response = await fetch('/api/config');
        const data = await response.json();
        if (data.safariApiKey) {
            AI_CONFIG.apiKey = data.safariApiKey;
            console.log('✅ Safari AI API Key loaded');
        }
    } catch (error) {
        console.warn('⚠️ Could not fetch API key:', error);
    }
}

// ============================================
// KNOWLEDGE BASE - Everything About the Platform
// ============================================

const KNOWLEDGE = {
    platform: {
        name: "BOSS & WATU WA MKONO",
        description: "A direct connection platform for employers and workers in Kenya",
        developer: "Safari Softwares",
        email: "safarisoftwares@gmail.com",
        phone: "+254112168732",
        version: "2.0.0"
    },
    categories: [
        "Construction", "Electrical", "Plumbing", "Chefs", "Cleaners", "Security",
        "Drivers/Trucking", "Farms", "Shops", "Sales", "Care Givers",
        "House Keeping", "Baby Sitting", "Tailoring", "Hardware",
        "Hotel Attendants", "Property Maintenance", "Delivery Services",
        "Clerks", "Property Managers", "Manufacturers", "Industries",
        "Tilling", "Others"
    ],
    freePlan: {
        postsPerDay: 3,
        jobViews: 10,
        workerContacts: 10,
        listingValidity: "7 days"
    },
    premiumPlan: {
        cost: "$1 per year",
        postsPerDay: "Unlimited",
        jobViews: "Unlimited",
        workerContacts: "Unlimited",
        listingValidity: "30 days",
        features: ["Premium badge", "Priority support", "Extended visibility"]
    },
    steps: {
        register: [
            "Click 'Sign In / Sign Up' in the top bar",
            "Enter your Full Name",
            "Enter your Phone Number (format: +254XXXXXXXXX)",
            "Create a Password (minimum 6 characters)",
            "Select your role: Employer, Worker, or Both",
            "Click 'Sign Up'"
        ],
        login: [
            "Click 'Sign In / Sign Up' in the top bar",
            "Enter your Phone Number",
            "Enter your Password",
            "Click 'Sign In'"
        ],
        postJob: [
            "Login to your account",
            "Click the 'Post a Job' tab",
            "Fill in: Company Name, Job Title, Category, Location, Vacancies, Payment, Gender Preference, Description",
            "Click 'Post Job'"
        ],
        postAvailability: [
            "Login to your account",
            "Click the 'Post Availability' tab",
            "Fill in: Your Name, Gender, Location, Available From/To, Additional Info",
            "Click 'Post Availability'"
        ],
        upgradePremium: [
            "Login to your account",
            "Go to the 'Premium' tab",
            "Click 'Request Premium ($1)'",
            "Pay KES 150 ($1 USD) to M-Pesa: +254112168732",
            "Enter your phone number in the form",
            "Enter your M-Pesa transaction code",
            "Click 'Submit Request'",
            "Admin will verify and activate within 24 hours"
        ],
        contact: [
            "Browse job listings or worker profiles",
            "Find the listing you are interested in",
            "Click the 'Contact' button on the listing",
            "The phone number will be displayed",
            "Call or SMS the person directly"
        ],
        report: [
            "Find the suspicious job or worker listing",
            "Click the 'Report' icon (🚩) on the listing",
            "Select a reason: Spam, Fake, Harassment, Scam, or Other",
            "Add additional details (optional)",
            "Click 'Submit Report'"
        ],
        adminLogin: [
            "Click 'Admin' button in the top bar",
            "Enter the Admin Password",
            "Click 'Login as Admin'",
            "The Admin Management Panel will appear"
        ]
    },
    shortcuts: {
        "Ctrl+Shift+A": "Open Admin Login",
        "Ctrl+Shift+L": "Open Login Modal",
        "Ctrl+Shift+I": "Show System Information",
        "Esc": "Close any open modal"
    },
    safetyTips: [
        "Meet in public places for initial meetings",
        "Verify identities before hiring or accepting work",
        "Agree on payment and terms upfront",
        "Inform someone of your whereabouts",
        "Trust your instincts - if something feels wrong, leave",
        "Report suspicious activity immediately"
    ],
    commonIssues: {
        "User not found": "Make sure you registered first. If you did, try registering again with the same phone number.",
        "Invalid password": "Passwords are case-sensitive. Make sure Caps Lock is off. Contact admin if you forgot your password.",
        "Daily post limit reached": "Free users can post 3 times per day. Upgrade to Premium for unlimited posts.",
        "Contact limit reached": "Free users can contact 10 workers per day. Upgrade to Premium for unlimited contacts.",
        "Listings not showing": "Check the category filter. Make sure you are on the correct tab (Jobs or Workers). Refresh the page.",
        "Can't see admin panel": "Make sure you are logged in as admin. The admin tab only appears after admin login."
    }
};

// ============================================
// FIND ANSWER IN KNOWLEDGE BASE
// ============================================

function findAnswer(question) {
    const q = question.toLowerCase();
    
    // Check if asking about categories
    if (q.includes('category') || q.includes('what are') || q.includes('list of')) {
        return "📂 The categories on BOSS & WATU WA MKONO are:\n\n" + 
               KNOWLEDGE.categories.map((c, i) => `${i+1}. ${c}`).join('\n') +
               "\n\nYou can filter listings by any of these categories using the 'Browse Categories' dropdown in the top bar.";
    }
    
    // Check if asking about posting a job
    if (q.includes('post a job') || q.includes('job post') || q.includes('how to post')) {
        return "📝 To post a job on BOSS & WATU WA MKONO:\n\n" +
               KNOWLEDGE.steps.postJob.map((s, i) => `${i+1}. ${s}`).join('\n') +
               "\n\nYour job will be visible for 7 days (Free) or 30 days (Premium).";
    }
    
    // Check if asking about posting availability
    if (q.includes('post availability') || q.includes('worker availability') || q.includes('available as a worker')) {
        return "✅ To post your availability on BOSS & WATU WA MKONO:\n\n" +
               KNOWLEDGE.steps.postAvailability.map((s, i) => `${i+1}. ${s}`).join('\n') +
               "\n\nYour listing will be active for 7 days (Free) or 30 days (Premium).";
    }
    
    // Check if asking about premium
    if (q.includes('premium') || q.includes('upgrade') || q.includes('subscribe')) {
        return "⭐ To upgrade to Premium on BOSS & WATU WA MKONO:\n\n" +
               KNOWLEDGE.steps.upgradePremium.map((s, i) => `${i+1}. ${s}`).join('\n') +
               "\n\nPREMIUM PLAN ($1/year):\n" +
               "• Unlimited job posts\n" +
               "• Unlimited views\n" +
               "• Unlimited contacts\n" +
               "• 30-day listing validity\n" +
               "• Premium badge\n" +
               "• Priority support";
    }
    
    // Check if asking about contacting
    if (q.includes('contact') || q.includes('call') || q.includes('message') || q.includes('reach')) {
        return "📞 To contact an employer or worker on BOSS & WATU WA MKONO:\n\n" +
               KNOWLEDGE.steps.contact.map((s, i) => `${i+1}. ${s}`).join('\n') +
               "\n\nYou must be logged in to contact others.";
    }
    
    // Check if asking about registering
    if (q.includes('register') || q.includes('sign up') || q.includes('create account')) {
        return "📝 To register on BOSS & WATU WA MKONO:\n\n" +
               KNOWLEDGE.steps.register.map((s, i) => `${i+1}. ${s}`).join('\n') +
               "\n\nYour phone number will be used for all your posts and cannot be changed.";
    }
    
    // Check if asking about login
    if (q.includes('login') || q.includes('sign in') || q.includes('log in')) {
        return "🔑 To login to BOSS & WATU WA MKONO:\n\n" +
               KNOWLEDGE.steps.login.map((s, i) => `${i+1}. ${s}`).join('\n');
    }
    
    // Check if asking about admin
    if (q.includes('admin') || q.includes('administrator')) {
        return "🔧 Admin access on BOSS & WATU WA MKONO:\n\n" +
               KNOWLEDGE.steps.adminLogin.map((s, i) => `${i+1}. ${s}`).join('\n') +
               "\n\nAdmin can manage users, premium subscriptions, jobs, workers, and reports.";
    }
    
    // Check if asking about reporting
    if (q.includes('report') || q.includes('flag') || q.includes('suspicious')) {
        return "🚩 To report a suspicious listing on BOSS & WATU WA MKONO:\n\n" +
               KNOWLEDGE.steps.report.map((s, i) => `${i+1}. ${s}`).join('\n') +
               "\n\nAdmin will review and take action.";
    }
    
    // Check if asking about shortcuts
    if (q.includes('shortcut') || q.includes('keyboard') || q.includes('hotkey')) {
        return "⌨️ Keyboard shortcuts for BOSS & WATU WA MKONO:\n\n" +
               Object.entries(KNOWLEDGE.shortcuts).map(([key, desc]) => `• ${key}: ${desc}`).join('\n');
    }
    
    // Check if asking about safety
    if (q.includes('safety') || q.includes('secure') || q.includes('safe')) {
        return "🛡️ Safety Guidelines for BOSS & WATU WA MKONO:\n\n" +
               KNOWLEDGE.safetyTips.map((s, i) => `${i+1}. ${s}`).join('\n');
    }
    
    // Check if asking about free vs premium
    if (q.includes('free plan') || q.includes('difference') || q.includes('compare')) {
        return "📊 Free Plan vs Premium Plan on BOSS & WATU WA MKONO:\n\n" +
               "FREE PLAN:\n" +
               `• ${KNOWLEDGE.freePlan.postsPerDay} posts per day\n` +
               `• ${KNOWLEDGE.freePlan.jobViews} job views\n` +
               `• ${KNOWLEDGE.freePlan.workerContacts} worker contacts\n` +
               `• ${KNOWLEDGE.freePlan.listingValidity} listing validity\n\n` +
               "PREMIUM PLAN ($1/year):\n" +
               "• Unlimited job posts\n" +
               "• Unlimited views\n" +
               "• Unlimited contacts\n" +
               "• 30-day listing validity\n" +
               "• Premium badge\n" +
               "• Priority support";
    }
    
    // Check if asking about developer
    if (q.includes('developer') || q.includes('created') || q.includes('who made')) {
        return "👨‍💻 BOSS & WATU WA MKONO was developed by Safari Softwares.\n\n" +
               `Email: ${KNOWLEDGE.platform.email}\n` +
               `Phone: ${KNOWLEDGE.platform.phone}\n` +
               `Version: ${KNOWLEDGE.platform.version}`;
    }
    
    // Check if asking about common issues
    for (const [issue, solution] of Object.entries(KNOWLEDGE.commonIssues)) {
        if (q.includes(issue.toLowerCase())) {
            return `🛠️ ${issue}:\n\n${solution}`;
        }
    }
    
    // Default response - specific to platform
    return "🤖 I'm the Safari AI Assistant for BOSS & WATU WA MKONO.\n\n" +
           "I can help you with:\n" +
           "• 📝 Posting a job\n" +
           "• ✅ Posting availability\n" +
           "• ⭐ Upgrading to Premium\n" +
           "• 📞 Contacting employers or workers\n" +
           "• 📂 Browsing categories\n" +
           "• 🔧 Admin access\n" +
           "• 🚩 Reporting suspicious listings\n" +
           "• 🛡️ Safety guidelines\n\n" +
           "What would you like to know?";
}

// ============================================
// CHAT WIDGET
// ============================================

function addChatWidget() {
    const widgetHTML = `
        <div id="chatButton" style="position:fixed;bottom:30px;right:30px;z-index:9999;">
            <button onclick="toggleChat()" style="
                background: #3498db;
                color: white;
                border: none;
                border-radius: 50%;
                width: 60px;
                height: 60px;
                font-size: 28px;
                cursor: pointer;
                box-shadow: 0 4px 15px rgba(0,0,0,0.2);
                transition: all 0.3s ease;
                display: flex;
                align-items: center;
                justify-content: center;
            ">
                <i class="fas fa-comment"></i>
            </button>
        </div>

        <div id="chatWindow" style="
            position: fixed;
            bottom: 100px;
            right: 30px;
            width: 380px;
            max-height: 500px;
            background: white;
            border-radius: 15px;
            box-shadow: 0 5px 30px rgba(0,0,0,0.15);
            z-index: 9998;
            display: none;
            flex-direction: column;
            overflow: hidden;
            border: 1px solid #e0e0e0;
        ">
            <div style="
                background: #2c3e50;
                color: white;
                padding: 15px 20px;
                display: flex;
                justify-content: space-between;
                align-items: center;
            ">
                <div>
                    <strong>🤖 Safari AI Assistant</strong>
                    <span style="font-size:0.75rem;opacity:0.8;display:block;">BOSS & WATU WA MKONO</span>
                </div>
                <button onclick="toggleChat()" style="
                    background: none;
                    border: none;
                    color: white;
                    font-size: 1.5rem;
                    cursor: pointer;
                ">&times;</button>
            </div>

            <div id="chatMessages" style="
                flex: 1;
                padding: 15px 20px;
                overflow-y: auto;
                min-height: 300px;
                max-height: 350px;
                background: #f8f9fa;
            ">
                <div style="text-align:center;color:#999;font-size:0.9rem;padding:20px 0;">
                    <i class="fas fa-robot" style="font-size:2rem;display:block;margin-bottom:10px;color:#3498db;"></i>
                    Hello! I'm the Safari AI Assistant.<br>
                    I know everything about BOSS & WATU WA MKONO.<br>
                    How can I help you today?
                </div>
            </div>

            <div style="
                padding: 10px 15px;
                border-top: 1px solid #e0e0e0;
                display: flex;
                gap: 10px;
                background: white;
            ">
                <input type="text" id="chatInput" placeholder="Ask about the platform..." style="
                    flex: 1;
                    padding: 10px 12px;
                    border: 1px solid #ddd;
                    border-radius: 25px;
                    font-size: 0.95rem;
                    outline: none;
                " onkeydown="if(event.key==='Enter') sendMessage()">
                <button onclick="sendMessage()" style="
                    background: #3498db;
                    color: white;
                    border: none;
                    border-radius: 50%;
                    width: 40px;
                    height: 40px;
                    cursor: pointer;
                    transition: background 0.3s;
                ">
                    <i class="fas fa-paper-plane"></i>
                </button>
            </div>
        </div>
    `;

    document.body.insertAdjacentHTML('beforeend', widgetHTML);
}

// ============================================
// CHAT FUNCTIONS
// ============================================

function toggleChat() {
    const window = document.getElementById('chatWindow');
    const button = document.getElementById('chatButton');
    if (window.style.display === 'flex') {
        window.style.display = 'none';
        button.querySelector('button').innerHTML = '<i class="fas fa-comment"></i>';
    } else {
        window.style.display = 'flex';
        button.querySelector('button').innerHTML = '<i class="fas fa-times"></i>';
        document.getElementById('chatInput').focus();
    }
}

function sendMessage() {
    const input = document.getElementById('chatInput');
    const message = input.value.trim();
    if (!message) return;

    addMessage('user', message);
    input.value = '';
    addTypingIndicator();

    // Use local knowledge base instead of API
    setTimeout(() => {
        removeTypingIndicator();
        const answer = findAnswer(message);
        addMessage('ai', answer);
    }, 500);
}

function addMessage(sender, text) {
    const messages = document.getElementById('chatMessages');
    const messageDiv = document.createElement('div');
    messageDiv.style.cssText = `
        margin-bottom: 12px;
        display: flex;
        justify-content: ${sender === 'user' ? 'flex-end' : 'flex-start'};
    `;

    const bubble = document.createElement('div');
    bubble.style.cssText = `
        max-width: 80%;
        padding: 10px 15px;
        border-radius: 15px;
        background: ${sender === 'user' ? '#3498db' : '#e9ecef'};
        color: ${sender === 'user' ? 'white' : '#333'};
        word-wrap: break-word;
        line-height: 1.5;
        font-size: 0.95rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    `;

    let formattedText = text
        .replace(/\n/g, '<br>')
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>');

    bubble.innerHTML = formattedText;
    messageDiv.appendChild(bubble);
    messages.appendChild(messageDiv);
    messages.scrollTop = messages.scrollHeight;
}

function addTypingIndicator() {
    const messages = document.getElementById('chatMessages');
    const typing = document.createElement('div');
    typing.id = 'typingIndicator';
    typing.style.cssText = `
        margin-bottom: 12px;
        display: flex;
        justify-content: flex-start;
    `;
    typing.innerHTML = `
        <div style="
            background: #e9ecef;
            padding: 10px 15px;
            border-radius: 15px;
            display: flex;
            gap: 5px;
        ">
            <span style="animation: pulse 1.4s infinite;">●</span>
            <span style="animation: pulse 1.4s infinite;animation-delay:0.2s;">●</span>
            <span style="animation: pulse 1.4s infinite;animation-delay:0.4s;">●</span>
        </div>
    `;
    messages.appendChild(typing);
    messages.scrollTop = messages.scrollHeight;

    if (!document.getElementById('pulseStyle')) {
        const style = document.createElement('style');
        style.id = 'pulseStyle';
        style.textContent = `
            @keyframes pulse {
                0%, 80%, 100% { opacity: 0.3; }
                40% { opacity: 1; }
            }
        `;
        document.head.appendChild(style);
    }
}

function removeTypingIndicator() {
    const typing = document.getElementById('typingIndicator');
    if (typing) typing.remove();
}

// ============================================
// QUICK REPLY SUGGESTIONS
// ============================================

function addQuickReplies() {
    const suggestions = [
        "How do I post a job?",
        "How do I upgrade to Premium?",
        "How do I contact a worker?",
        "What are the categories?"
    ];

    const container = document.createElement('div');
    container.style.cssText = `
        display: flex;
        gap: 8px;
        flex-wrap: wrap;
        padding: 8px 15px;
        border-top: 1px solid #e0e0e0;
        background: white;
    `;

    suggestions.forEach(text => {
        const btn = document.createElement('button');
        btn.textContent = text;
        btn.style.cssText = `
            background: #f0f0f0;
            border: none;
            border-radius: 20px;
            padding: 6px 14px;
            font-size: 0.8rem;
            cursor: pointer;
            transition: background 0.3s;
            color: #333;
        `;
        btn.onmouseover = () => btn.style.background = '#e0e0e0';
        btn.onmouseout = () => btn.style.background = '#f0f0f0';
        btn.onclick = () => {
            document.getElementById('chatInput').value = text;
            sendMessage();
        };
        container.appendChild(btn);
    });

    const chatWindow = document.getElementById('chatWindow');
    chatWindow.insertBefore(container, chatWindow.lastElementChild);
}

// ============================================
// INITIALIZE
// ============================================

document.addEventListener('DOMContentLoaded', function() {
    fetchApiKey().then(() => {
        if (!document.getElementById('chatButton')) {
            addChatWidget();
            setTimeout(addQuickReplies, 500);
        }
    });
});

// Expose functions globally
window.toggleChat = toggleChat;
window.sendMessage = sendMessage;
window.addMessage = addMessage;