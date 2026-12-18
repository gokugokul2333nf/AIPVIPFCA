"""Default admin accounts and the starter question bank.

Keywords are the concepts a good answer should mention. Alternatives for the same
concept are separated by "|" (any one of them counts as a match).
"""

DEFAULT_ADMINS = [
    {"name": "Admin One", "username": "admin1", "email": "admin1@interviewer.local", "password": "admin123", "priority": 3},
    {"name": "Admin Two", "username": "admin2", "email": "admin2@interviewer.local", "password": "admin456", "priority": 2},
    {"name": "Admin Three", "username": "admin3", "email": "admin3@interviewer.local", "password": "admin789", "priority": 1},
]

CATEGORIES = [
    "Science & Technology",
    "Python Programming",
    "Web Development",
    "Data Science & AI",
    "HR & Behavioral",
]

DIFFICULTIES = ["Easy", "Medium", "Hard"]


def _q(category, difficulty, text, keywords, ideal, hint):
    return {"category": category, "difficulty": difficulty, "text": text,
            "keywords": keywords, "ideal": ideal, "hint": hint}


ST, PY, WEB, DS, HR = CATEGORIES

QUESTIONS = [
    # ---------------- Science & Technology ----------------
    _q(ST, "Easy", "How has artificial intelligence impacted modern society?",
       ["automation", "healthcare|medical", "data", "jobs|employment", "decision", "ethics|privacy|bias"],
       "AI has automated routine work, improved healthcare diagnosis, powered recommendations and "
       "assistants using large amounts of data, and changed jobs. It also raises ethics, privacy and bias concerns.",
       "Think about everyday uses (phones, healthcare, transport) and the risks."),
    _q(ST, "Easy", "What is the internet and how does it work at a basic level?",
       ["network", "computers|devices", "protocol|tcp|ip", "server", "data|packets", "router"],
       "The internet is a global network of computers that exchange data in packets using protocols like TCP/IP. "
       "Routers forward packets between networks and servers respond to client requests.",
       "Mention networks, packets, protocols and servers."),
    _q(ST, "Easy", "Why is renewable energy important for the future?",
       ["climate|global warming", "solar", "wind", "fossil", "sustainable|sustainability", "emissions|carbon"],
       "Renewable energy such as solar and wind reduces carbon emissions and dependence on fossil fuels, "
       "slows climate change and provides sustainable long-term power.",
       "Compare renewables with fossil fuels."),
    _q(ST, "Easy", "What is cloud computing?",
       ["internet", "servers", "storage", "on-demand|demand", "scalable|scalability", "cost"],
       "Cloud computing is on-demand delivery of computing resources like servers, storage and software over "
       "the internet. It is scalable and you pay only for what you use, reducing cost.",
       "Think of renting computing power instead of owning it."),
    _q(ST, "Medium", "Explain the difference between machine learning and traditional programming.",
       ["rules", "data", "model", "learn|learns|learning", "patterns", "predictions|predict"],
       "In traditional programming a developer writes explicit rules. In machine learning a model learns "
       "patterns from data and uses them to make predictions on new inputs.",
       "Who writes the rules in each approach?"),
    _q(ST, "Medium", "What is cybersecurity and why is it important for organizations?",
       ["attacks|threats", "data", "encryption", "phishing|malware", "privacy", "authentication|access"],
       "Cybersecurity protects systems and data from threats such as phishing, malware and attacks using "
       "encryption, authentication and access control. It protects privacy, money and reputation.",
       "Name common threats and common defences."),
    _q(ST, "Medium", "How does blockchain technology work?",
       ["ledger", "blocks", "hash", "decentralized|distributed", "consensus", "immutable|tamper"],
       "A blockchain is a distributed ledger of blocks linked by cryptographic hashes. Nodes agree on new "
       "blocks through consensus, which makes the record decentralized and tamper resistant.",
       "Talk about blocks, hashes and consensus."),
    _q(ST, "Medium", "What role does 5G play in emerging technologies?",
       ["speed|faster", "latency", "iot|devices", "bandwidth", "autonomous|vehicles", "smart"],
       "5G offers higher speed, more bandwidth and very low latency, enabling IoT devices, smart cities, "
       "autonomous vehicles and real-time applications.",
       "Focus on latency and connected devices."),
    _q(ST, "Hard", "Discuss the ethical challenges of deploying AI in critical decision making.",
       ["bias", "transparency|explainability", "accountability", "privacy", "fairness", "regulation|oversight"],
       "AI in critical decisions raises bias and fairness issues from training data, lack of transparency "
       "and explainability, unclear accountability, privacy risks, and the need for regulation and human oversight.",
       "Think about who is responsible when an AI decision is wrong."),
    _q(ST, "Hard", "How could quantum computing change cryptography?",
       ["qubits", "superposition", "shor", "encryption|rsa", "post-quantum", "factoring"],
       "Quantum computers use qubits and superposition. Shor's algorithm can factor large numbers quickly, "
       "breaking RSA-style encryption, which is why post-quantum cryptography is being developed.",
       "Mention Shor's algorithm and RSA."),
    _q(ST, "Hard", "Explain how large language models are trained.",
       ["data|text", "tokens", "transformer", "neural|network", "parameters", "fine-tuning|feedback"],
       "Large language models are transformer neural networks with billions of parameters, trained on huge "
       "text corpora to predict the next token, then refined with fine-tuning and human feedback.",
       "Pre-training then fine-tuning."),
    _q(ST, "Hard", "What are the main challenges in scaling renewable energy grids?",
       ["storage|batteries", "intermittent|intermittency", "grid", "transmission", "demand", "cost|investment"],
       "Solar and wind are intermittent, so grids need storage like batteries, better transmission lines, "
       "demand balancing and large investment to stay reliable.",
       "What happens when the sun is not shining?"),

    # ---------------- Python Programming ----------------
    _q(PY, "Easy", "What is the difference between a list and a tuple in Python?",
       ["mutable", "immutable", "brackets|parentheses", "performance|faster", "hashable|dictionary key"],
       "A list is mutable and written with square brackets; a tuple is immutable and written with parentheses. "
       "Tuples are slightly faster and hashable, so they can be dictionary keys.",
       "Can you change it after creating it?"),
    _q(PY, "Easy", "What are Python's basic data types?",
       ["int|integer", "float", "string|str", "bool|boolean", "list", "dict|dictionary"],
       "Python's basic types include int, float, str, bool, and collections such as list, tuple, set and dict.",
       "Numbers, text, true/false and collections."),
    _q(PY, "Easy", "What is a function in Python and why do we use it?",
       ["def", "reuse|reusable", "parameters|arguments", "return", "modular|organize"],
       "A function is a reusable block of code defined with def. It takes parameters, can return a value and "
       "keeps programs modular and organised.",
       "Think about avoiding repeated code."),
    _q(PY, "Easy", "How do you handle exceptions in Python?",
       ["try", "except", "finally", "raise", "error"],
       "Exceptions are handled with try and except blocks; finally runs clean-up code and raise throws an error "
       "deliberately.",
       "Name the keywords used."),
    _q(PY, "Medium", "Explain list comprehensions with an example.",
       ["concise|compact", "loop|for", "condition|if", "expression", "new list"],
       "A list comprehension is a concise way to build a new list from an expression and a for loop with an "
       "optional if condition, for example [x*x for x in nums if x > 0].",
       "Give an example with a for and an if."),
    _q(PY, "Medium", "What are decorators in Python?",
       ["function", "wrap|wrapper", "@", "behavior|behaviour", "without modifying|modify"],
       "A decorator is a function that wraps another function to add behaviour without modifying its code, "
       "applied with the @ syntax, for example for logging or authentication.",
       "Think of the @ symbol above a function."),
    _q(PY, "Medium", "What is the difference between deep copy and shallow copy?",
       ["copy", "nested", "reference|references", "deepcopy", "independent"],
       "A shallow copy copies the outer object but keeps references to nested objects; a deep copy (copy.deepcopy) "
       "recursively copies everything so the new object is fully independent.",
       "What happens to nested lists?"),
    _q(PY, "Medium", "How does Python manage memory?",
       ["reference counting|reference", "garbage collector|garbage", "heap", "objects", "cycles"],
       "Python stores objects on a private heap, frees them through reference counting, and runs a garbage "
       "collector to clean up reference cycles.",
       "Reference counting plus a garbage collector."),
    _q(PY, "Hard", "Explain the Global Interpreter Lock (GIL) and its impact on multithreading.",
       ["gil", "threads|threading", "cpu-bound|cpu", "io-bound|i/o", "multiprocessing", "lock"],
       "The GIL is a lock that allows only one thread to execute Python bytecode at a time, so CPU-bound threads do "
       "not run in parallel. Threads still help I/O-bound work; multiprocessing is used for CPU-bound parallelism.",
       "CPU-bound vs I/O-bound workloads."),
    _q(PY, "Hard", "What are generators and how do they differ from iterators?",
       ["yield", "lazy|lazily", "memory", "iterator", "next", "state"],
       "Generators are functions that use yield to produce values lazily, keeping their state between next() "
       "calls. Every generator is an iterator, but generators are simpler to write and memory efficient.",
       "Think about yield and memory."),
    _q(PY, "Hard", "How does asyncio work in Python?",
       ["event loop|loop", "async", "await", "coroutines|coroutine", "concurrent|concurrency", "non-blocking"],
       "asyncio runs coroutines defined with async def on an event loop. await pauses a coroutine during "
       "non-blocking I/O so others run, giving concurrency in a single thread.",
       "Event loop, async and await."),
    _q(PY, "Hard", "Explain metaclasses in Python.",
       ["class", "type", "instance|instances", "create|creation", "__new__|new", "customize"],
       "A metaclass is the class of a class: type creates classes the way classes create instances. Defining a "
       "metaclass with __new__ or __init__ lets you customise class creation.",
       "What creates a class?"),

    # ---------------- Web Development ----------------
    _q(WEB, "Easy", "What is the difference between HTML and CSS?",
       ["structure", "style|styling", "layout", "content", "colors|fonts"],
       "HTML defines the structure and content of a page; CSS controls its style, such as layout, colours and fonts.",
       "Structure vs presentation."),
    _q(WEB, "Easy", "What happens when you type a URL into a browser?",
       ["dns", "ip", "request|http", "server", "response", "render"],
       "The browser resolves the domain via DNS to an IP address, sends an HTTP request to the server, receives a "
       "response with HTML, CSS and JavaScript, and renders the page.",
       "Start with DNS."),
    _q(WEB, "Easy", "What is responsive web design?",
       ["devices|screen", "media queries|media", "flexible|fluid", "mobile", "layout"],
       "Responsive design makes a layout adapt to different devices and screen sizes using fluid grids, "
       "flexible images and CSS media queries, especially for mobile.",
       "Think about phones vs desktops."),
    _q(WEB, "Easy", "What are GET and POST methods in HTTP?",
       ["get", "post", "retrieve|fetch", "submit|send", "url", "body"],
       "GET retrieves data and sends parameters in the URL; POST submits data to the server in the request body, "
       "for example a form.",
       "Where does each method put its data?"),
    _q(WEB, "Medium", "Explain how Flask handles routing.",
       ["route", "decorator|@app", "url", "function|view", "methods"],
       "Flask maps URLs to view functions with the @app.route decorator, which can restrict HTTP methods and "
       "capture URL variables.",
       "The @app.route decorator."),
    _q(WEB, "Medium", "What is a REST API?",
       ["resources", "http", "stateless", "json", "endpoints", "get|post|put|delete"],
       "A REST API exposes resources at endpoints and uses HTTP methods like GET, POST, PUT and DELETE. It is "
       "stateless and usually exchanges JSON.",
       "Resources, methods and statelessness."),
    _q(WEB, "Medium", "How do cookies and sessions work?",
       ["cookie", "session", "browser", "server", "id|identifier", "state"],
       "HTTP is stateless, so the server stores a session and gives the browser a cookie with a session id or "
       "signed data that is sent back with each request to keep state.",
       "How does a site remember you are logged in?"),
    _q(WEB, "Medium", "What is the box model in CSS?",
       ["content", "padding", "border", "margin", "width"],
       "Every element is a box made of content, padding, border and margin; box-sizing decides whether width "
       "includes padding and border.",
       "Four layers around content."),
    _q(WEB, "Hard", "How would you secure a web application against common attacks?",
       ["sql injection|injection", "xss", "csrf", "hashing|hash", "https", "validation"],
       "Use parameterised queries against SQL injection, escape output against XSS, CSRF tokens on forms, "
       "hashed passwords, HTTPS everywhere, and validate all input.",
       "Think about the OWASP top ten."),
    _q(WEB, "Hard", "Explain how you would improve the performance of a slow web page.",
       ["caching|cache", "compress|minify", "images", "lazy", "cdn", "database|queries"],
       "Measure first, then add caching, compress and minify assets, optimise and lazy-load images, use a CDN, "
       "reduce requests and speed up slow database queries.",
       "Front-end and back-end both matter."),
    _q(WEB, "Hard", "What is the difference between server-side rendering and client-side rendering?",
       ["server", "browser|client", "seo", "javascript", "initial load|first", "hydration|interactive"],
       "With server-side rendering the server sends ready HTML, which helps SEO and first load; with client-side "
       "rendering the browser builds the page with JavaScript, which is more interactive after load.",
       "Who builds the HTML?"),
    _q(WEB, "Hard", "How does WebSocket differ from HTTP?",
       ["persistent", "bidirectional|two-way", "real-time", "handshake", "connection"],
       "HTTP is request-response; WebSocket upgrades an HTTP handshake into a persistent, bidirectional "
       "connection for real-time communication such as chat.",
       "Think about chat apps."),

    # ---------------- Data Science & AI ----------------
    _q(DS, "Easy", "What is the difference between supervised and unsupervised learning?",
       ["labeled|labelled", "unlabeled|unlabelled", "classification|regression", "clustering", "target"],
       "Supervised learning trains on labelled data with a target for classification or regression; unsupervised "
       "learning finds structure in unlabelled data, such as clustering.",
       "Does the data have labels?"),
    _q(DS, "Easy", "What is data cleaning and why is it important?",
       ["missing", "duplicates", "outliers", "errors", "quality", "accurate|accuracy"],
       "Data cleaning fixes missing values, duplicates, outliers and errors so the data is high quality and models "
       "give accurate results.",
       "Garbage in, garbage out."),
    _q(DS, "Easy", "What is NumPy used for?",
       ["arrays", "numerical|numeric", "fast|performance", "matrix|matrices", "vectorized|vectorised"],
       "NumPy provides fast multi-dimensional arrays and vectorised numerical operations such as matrix maths.",
       "Arrays and speed."),
    _q(DS, "Easy", "What is natural language processing?",
       ["text", "language", "tokenization|tokens", "sentiment", "translation", "chatbots|speech"],
       "NLP lets computers understand human language text and speech, with tasks like tokenization, sentiment "
       "analysis, translation and chatbots.",
       "Computers and human language."),
    _q(DS, "Medium", "Explain overfitting and how to prevent it.",
       ["training", "generalize|generalise", "validation", "regularization|regularisation", "cross-validation", "more data"],
       "Overfitting is when a model memorises training data and fails to generalise. Prevent it with validation "
       "sets, cross-validation, regularisation, simpler models and more data.",
       "Good on training data, bad on new data."),
    _q(DS, "Medium", "What evaluation metrics would you use for a classification model?",
       ["accuracy", "precision", "recall", "f1", "confusion matrix", "roc|auc"],
       "Accuracy, precision, recall, F1 score, the confusion matrix and ROC-AUC, choosing based on class balance and "
       "the cost of errors.",
       "Accuracy is not enough for imbalanced data."),
    _q(DS, "Medium", "How does a decision tree work?",
       ["split|splits", "features", "nodes", "leaf", "entropy|gini", "depth"],
       "A decision tree splits data on features at each node using measures like Gini or entropy until it reaches "
       "leaf nodes with predictions; depth controls complexity.",
       "Questions that split the data."),
    _q(DS, "Medium", "What is feature engineering?",
       ["features", "transform", "encoding", "scaling|normalization", "domain", "performance"],
       "Feature engineering creates and transforms input features, such as encoding categories and scaling numbers, "
       "using domain knowledge to improve model performance.",
       "Better inputs, better models."),
    _q(DS, "Hard", "Explain the bias-variance trade-off.",
       ["bias", "variance", "underfitting", "overfitting", "complexity", "error"],
       "High bias means underfitting from a too-simple model; high variance means overfitting from a too-complex "
       "model. Total error is minimised by balancing model complexity.",
       "Underfit vs overfit."),
    _q(DS, "Hard", "How do transformers and attention mechanisms work?",
       ["attention", "self-attention", "tokens", "parallel", "encoder|decoder", "context"],
       "Transformers use self-attention so each token weighs every other token for context, processing sequences in "
       "parallel with encoder and decoder stacks.",
       "Every word looks at every other word."),
    _q(DS, "Hard", "How would you handle an imbalanced dataset?",
       ["oversampling|smote", "undersampling", "class weights|weights", "precision|recall", "stratified", "resampling"],
       "Use resampling such as SMOTE oversampling or undersampling, class weights, stratified splits, and judge with "
       "precision, recall or F1 instead of accuracy.",
       "Resampling and better metrics."),
    _q(DS, "Hard", "Explain gradient descent and its variants.",
       ["gradient", "learning rate", "loss|cost", "stochastic|sgd", "mini-batch|batch", "adam|momentum"],
       "Gradient descent minimises a loss by stepping against the gradient scaled by a learning rate. Variants "
       "include batch, stochastic (SGD), mini-batch, and optimisers like momentum and Adam.",
       "Walking downhill on the loss surface."),

    # ---------------- HR & Behavioral ----------------
    _q(HR, "Easy", "Tell me about yourself.",
       ["education|degree", "experience|internship", "skills", "projects", "goals|career"],
       "A short summary of education, relevant experience or internships, key skills, a notable project and career "
       "goals that fit the role.",
       "Past, present, future in under two minutes."),
    _q(HR, "Easy", "Why do you want to work for our company?",
       ["growth|learn", "values|culture", "role", "skills", "contribute", "company"],
       "Show you researched the company, connect its values and culture to your own, explain how your skills fit the "
       "role and how you will contribute and grow.",
       "Connect your goals to what the company does."),
    _q(HR, "Easy", "What are your strengths and weaknesses?",
       ["strength", "weakness", "example", "improve|improving", "team|work"],
       "Name a real strength with an example, and a genuine weakness with the steps you are taking to improve it.",
       "Be honest and show self-awareness."),
    _q(HR, "Easy", "Where do you see yourself in five years?",
       ["growth|grow", "skills", "responsibility|lead", "goals", "company"],
       "Describe realistic growth: deeper skills, more responsibility or leadership, and goals that align with the company.",
       "Ambitious but realistic."),
    _q(HR, "Medium", "Describe a challenging situation at work or college and how you handled it.",
       ["situation", "task", "action", "result", "learned|learnt"],
       "Use the STAR method: describe the situation and task, the actions you took and the result, and what you learned.",
       "Use the STAR method."),
    _q(HR, "Medium", "How do you handle pressure and tight deadlines?",
       ["prioritize|prioritise", "plan|planning", "communicate|communication", "calm", "time management|time"],
       "Prioritise tasks, plan and break work down, manage time, stay calm and communicate early about risks, "
       "with a concrete example.",
       "Give a real example."),
    _q(HR, "Medium", "Tell me about a time you worked in a team.",
       ["team", "role", "collaborate|collaboration", "communication", "result|outcome", "conflict"],
       "Describe the team goal, your role, how you collaborated and communicated, any conflict and the outcome.",
       "What was your specific contribution?"),
    _q(HR, "Medium", "How do you keep your skills up to date?",
       ["courses|course", "projects", "reading|read", "practice", "community|open source", "certifications"],
       "Online courses and certifications, side projects, reading documentation and blogs, regular practice and "
       "taking part in communities or open source.",
       "Name concrete habits."),
    _q(HR, "Hard", "Describe a time you failed and what you learned from it.",
       ["failure|failed", "responsibility|accountable", "learned|learnt", "improve|changed", "result"],
       "Pick a real failure, take responsibility, explain what you learned and how you changed your approach, "
       "with a later result that shows improvement.",
       "Ownership and growth."),
    _q(HR, "Hard", "How would you resolve a conflict with a teammate?",
       ["listen|listening", "understand|perspective", "communicate|discussion", "compromise|solution", "respect", "manager|escalate"],
       "Talk privately, listen to understand their perspective, communicate respectfully, look for a compromise "
       "solution focused on the goal, and escalate to a manager only if needed.",
       "Listen first."),
    _q(HR, "Hard", "Tell me about a time you showed leadership.",
       ["lead|led", "team", "decision", "motivate|motivated", "result|outcome", "responsibility"],
       "Describe a situation where you took responsibility, led a team, made decisions, motivated others and "
       "delivered a measurable outcome.",
       "Leadership without a title counts."),
    _q(HR, "Hard", "Why should we hire you over other candidates?",
       ["skills", "experience", "value", "fit|culture", "results|achievements", "motivated|passion"],
       "Summarise the skills and experience that match the role, achievements that prove results, the value you "
       "add, cultural fit and genuine motivation.",
       "Your unique value in one minute."),
]
