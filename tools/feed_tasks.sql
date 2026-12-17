BEGIN;

SET LOCAL TIME ZONE 'UTC';

TRUNCATE checklist_items, tasks RESTART IDENTITY;

CREATE TEMPORARY TABLE task_kinds (
    name text NOT NULL,
    description text NOT NULL,
    subjects text[] NOT NULL,
    steps text[] NOT NULL
) ON COMMIT DROP;

INSERT INTO task_kinds (name, description, subjects, steps) VALUES
(
    'Prepare the {} presentation',
    'I am presenting this to the whole department, so the {} slides need to be clear, short and easy to read from the back of the room.',
    ARRAY['quarterly results', 'new hire onboarding', 'product roadmap', 'customer research', 'security awareness', 'annual budget', 'brand refresh', 'partner summit', 'sales kick-off', 'accessibility audit'],
    ARRAY['Agree on the main message with my manager', 'Collect the facts and figures', 'Draft the outline', 'Write the opening', 'Build the slides', 'Replace long text with charts or pictures', 'Write the speaker notes', 'Rehearse out loud with a timer', 'Ask a colleague for feedback', 'Send the slides to everyone who attended']
),
(
    'Write the job description for a {}',
    'The team has approval to hire a {}. The posting should describe the real day-to-day work and avoid a long wish list.',
    ARRAY['senior backend developer', 'product designer', 'data analyst', 'customer support lead', 'marketing manager', 'warehouse coordinator', 'QA engineer', 'sales representative', 'technical writer', 'finance assistant'],
    ARRAY['Talk to the hiring manager about the role', 'List the main responsibilities', 'Separate must-have from nice-to-have skills', 'Confirm the salary range with HR', 'Describe the team and how it works', 'Check the wording for bias', 'Explain the interview process', 'Get approval from the department head', 'Publish it on the careers page', 'Share the link with the team for referrals']
),
(
    'Fix the bug in {}',
    'Several customers reported a problem with {} this week. Support has screenshots and a workaround, but we need a proper fix.',
    ARRAY['the checkout form', 'the password reset email', 'the invoice export', 'the mobile menu', 'the search filters', 'the calendar sync', 'the image upload', 'the notification settings', 'the shopping cart total', 'the currency converter'],
    ARRAY['Read the support tickets', 'Reproduce the problem locally', 'Check the logs for errors', 'Find the change that introduced it', 'Write a failing test', 'Fix the cause', 'Run the full test suite', 'Ask for a code review', 'Deploy to staging and check it there', 'Tell support that the fix is live']
),
(
    'Migrate {} to the new server',
    'The old server is being switched off soon, so {} has to move. Plan for a short outage outside working hours.',
    ARRAY['the company wiki', 'the customer database', 'the file archive', 'the booking system', 'the mailing list', 'the photo library', 'the reporting dashboard', 'the staff directory', 'the ticketing system', 'the time tracker'],
    ARRAY['List everything that depends on it', 'Take a full backup', 'Set up the new environment', 'Do a trial migration', 'Compare the data on both sides', 'Agree on a maintenance window', 'Announce the downtime', 'Run the migration', 'Update the DNS records', 'Switch off the old copy']
),
(
    'Organise the team offsite in {}',
    'Two days in {} with the whole team: one for planning and one for doing something fun together. Keep an eye on the budget.',
    ARRAY['Barcelona', 'Prague', 'Edinburgh', 'Copenhagen', 'Vienna', 'Porto', 'Amsterdam', 'Budapest', 'Dublin', 'Ljubljana'],
    ARRAY['Poll the team for dates', 'Confirm the budget', 'Compare hotels near the centre', 'Book a meeting room', 'Collect dietary requirements', 'Draft the agenda', 'Arrange travel for everyone', 'Book the group dinner', 'Share the schedule and packing list', 'Send a feedback form afterwards']
),
(
    'Review the contract with {}',
    'Our agreement with {} renews soon. I want to check the terms and the price before it rolls over automatically.',
    ARRAY['the cleaning company', 'the cloud provider', 'the printing supplier', 'the catering company', 'the recruitment agency', 'the office landlord', 'the payroll provider', 'the courier service', 'the translation agency', 'the insurance broker'],
    ARRAY['Find the signed copy', 'Note the renewal and notice dates', 'Compare the price with last year', 'List the problems we have had so far', 'Get two competing quotes', 'Ask legal to check the liability terms', 'Prepare the points to negotiate', 'Call the account manager', 'Get the changes in writing', 'File the signed version']
),
(
    'Prepare the first week for {}',
    'Get everything ready for {} before Monday, so the first week is not spent waiting for accounts and a laptop.',
    ARRAY['Marta in design', 'Tom in customer support', 'Aisha in engineering', 'Daniel in finance', 'Yuki in marketing', 'Carlos in sales', 'Ingrid in legal', 'Omar in operations', 'Chloe in product', 'Viktor in data'],
    ARRAY['Order the laptop', 'Create the email account', 'Request system access', 'Prepare the desk and door badge', 'Choose an onboarding buddy', 'Plan introductions with each team', 'Share the staff handbook', 'Book a welcome lunch', 'Agree on goals for the first month', 'Schedule a check-in for Friday']
),
(
    'Write a newsletter about {}',
    'Subscribers should learn about {} in under a minute of reading. One clear story, one button, no clutter.',
    ARRAY['the spring collection', 'the loyalty programme', 'the new store opening', 'our sustainability goals', 'the summer sale', 'the mobile app launch', 'our favourite customer stories', 'the holiday opening hours', 'the charity partnership', 'the behind-the-scenes tour'],
    ARRAY['Choose the main story', 'Write a few subject lines to compare', 'Draft the text', 'Pick the photos', 'Add the link to the landing page', 'Check the layout on a phone', 'Proofread it twice', 'Send a test to the team', 'Schedule the send', 'Check the open and click rates']
),
(
    'Interview candidates for the {} position',
    'We have a shortlist for the {} position. Every candidate should get the same questions and an answer within a week.',
    ARRAY['frontend developer', 'project manager', 'content editor', 'store manager', 'DevOps engineer', 'account manager', 'UX researcher', 'legal assistant', 'operations lead', 'receptionist'],
    ARRAY['Read the applications', 'Agree on the scorecard', 'Prepare the questions', 'Invite the candidates', 'Book a quiet room', 'Brief the other interviewers', 'Hold the interviews', 'Write up the notes on the same day', 'Compare scores with the panel', 'Send an answer to everyone']
),
(
    'Submit the expense report for {}',
    'Finance closes the books at the end of the month, and everything I paid for {} is still on my own card.',
    ARRAY['the Berlin conference', 'the client visit to Zurich', 'the team lunch', 'the trade fair in Milan', 'the training course in Leeds', 'the new office chairs', 'the sales trip to Madrid', 'the home office equipment', 'the workshop in Hamburg', 'the farewell dinner'],
    ARRAY['Find all the receipts', 'Photograph the paper receipts', 'Download the card statement', 'Convert any foreign currencies', 'Choose the right cost centre', 'Fill in the expense form', 'Explain anything unusual', 'Attach the receipts', 'Send it to my manager for approval', 'Check that the money arrived']
),
(
    'Update the documentation for {}',
    'People keep asking the same questions about {} because the current page is out of date. It should be possible to follow it without help.',
    ARRAY['the payments API', 'the deployment process', 'the returns policy', 'the warehouse scanner', 'the backup procedure', 'the customer portal', 'the phone system', 'the design system', 'the analytics setup', 'the on-call rota'],
    ARRAY['Collect the common questions', 'Mark the outdated sections', 'Walk through the process myself', 'Rewrite the introduction', 'Add fresh screenshots', 'Fix the broken links', 'Add a troubleshooting section', 'Have a new colleague try it out', 'Publish the new version', 'Archive the old page']
),
(
    'Run a customer survey about {}',
    'We keep guessing what customers think about {}. A short survey should give us something real to discuss in the next planning meeting.',
    ARRAY['delivery times', 'the new packaging', 'our support chat', 'the mobile app', 'the subscription plans', 'the store layout', 'the checkout experience', 'product quality', 'the return process', 'the loyalty card'],
    ARRAY['Define what we want to learn', 'Write the questions', 'Cut it down to two minutes', 'Choose who receives it', 'Pick a small thank-you gift', 'Test it with colleagues', 'Send the invitations', 'Send one friendly reminder', 'Summarise the answers', 'Present the findings']
),
(
    'Plan the launch of {}',
    'Marketing, support and the product team all need to be ready on the day {} goes live. This covers the last few weeks before that.',
    ARRAY['the online booking page', 'the winter catalogue', 'the referral programme', 'the self-service kiosk', 'the gift card shop', 'the community forum', 'the vegan menu', 'the student discount', 'the company podcast', 'the repair service'],
    ARRAY['Fix the launch date', 'Agree on who does what', 'Write the announcement', 'Prepare the social media posts', 'Brief the support team', 'Decide how we measure success', 'Do a full test run', 'Agree on a backup plan', 'Publish the announcement', 'Collect the first reactions']
),
(
    'Get quotes for {}',
    'We need at least three comparable offers for {} before anyone can approve the spending.',
    ARRAY['new office windows', 'the website redesign', 'repainting the reception', 'a fleet of delivery bikes', 'the summer party catering', 'replacing the meeting room screens', 'the annual fire safety check', 'new staff uniforms', 'soundproofing the phone booths', 'the warehouse shelving'],
    ARRAY['Write down the requirements', 'Set a maximum budget', 'Ask colleagues for recommendations', 'Shortlist the suppliers', 'Send out the request', 'Answer the suppliers'' questions', 'Compare the offers side by side', 'Check the references', 'Ask for a better price', 'Send the recommendation for approval']
),
(
    'Clean up {}',
    'Nobody can find anything in {} any more. Sort out what we keep, what we archive and who keeps things tidy from now on.',
    ARRAY['the marketing drive', 'the support inbox', 'the design files', 'the sales contacts', 'the training materials', 'the project archive', 'the product photo folder', 'the meeting notes', 'the supplier list', 'the template library'],
    ARRAY['Ask the team what they really use', 'Make a backup', 'Delete the duplicates', 'Archive everything from past years', 'Agree on a naming rule', 'Create a simple structure', 'Move things to the right place', 'Check who has access', 'Write a short guide', 'Name someone to keep things tidy']
),
(
    'Prepare for the meeting with {}',
    'The meeting with {} only lasts an hour. I want to know exactly what we need to agree on before I walk in.',
    ARRAY['the city council', 'the new investors', 'the works council', 'our biggest client', 'the regional manager', 'the design agency', 'the external auditors', 'the school board', 'the tenants'' association', 'the board of directors'],
    ARRAY['Read the notes from last time', 'Set the goal for the meeting', 'Send the agenda', 'Confirm who is coming', 'Collect the documents', 'Prepare answers to difficult questions', 'Book the room and the screen', 'Print the handouts', 'Agree on who takes notes', 'Send the follow-up']
),
(
    'Train the team on {}',
    'Everyone should feel confident about {} by the end of the session. Short explanations, plenty of practice.',
    ARRAY['the new accounting software', 'data protection rules', 'handling complaints', 'the emergency procedures', 'the new cash register', 'writing clear emails', 'the inventory scanner', 'spotting phishing emails', 'first aid basics', 'giving useful feedback'],
    ARRAY['Ask the team what they struggle with', 'Set the goals', 'Prepare realistic examples', 'Make the handout', 'Book the training room', 'Invite the participants', 'Test the equipment', 'Run the session', 'Collect feedback', 'Plan a refresher']
),
(
    'Analyse {}',
    'Management asked for the story behind {}. They need a one-page summary with a recommendation, not a spreadsheet.',
    ARRAY['last month''s website traffic', 'the drop in newsletter signups', 'customer churn', 'support response times', 'the abandoned shopping carts', 'the warehouse delays', 'the ad campaign results', 'the office energy use', 'staff overtime', 'store visitor numbers'],
    ARRAY['Clarify the question', 'Export the data', 'Deal with the missing values', 'Compare with the same period last year', 'Look for outliers', 'Split the numbers by group', 'Draw the key charts', 'Discuss the findings with the team', 'Write the summary', 'Recommend the next steps']
),
(
    'Automate {}',
    'Someone still takes care of {} by hand every week. A small script or an existing tool should take over, with a warning when something fails.',
    ARRAY['the weekly sales report', 'the invoice reminders', 'the database backups', 'the stock alerts', 'the shift schedule', 'the welcome emails', 'the timesheet collection', 'the release notes', 'the software updates', 'the meeting room bookings'],
    ARRAY['Write down the manual steps', 'Measure how long it takes now', 'Compare existing tools', 'Get access to the data', 'Build a first version', 'Test it with last week''s data', 'Add a failure alert', 'Run it alongside the manual process', 'Document how it works', 'Retire the manual version']
),
(
    'Write a blog post about {}',
    'The company blog has been quiet for a while. This post is about {} and should sound like a person, not a press release.',
    ARRAY['working across time zones', 'our first year in business', 'reducing packaging waste', 'how we choose suppliers', 'life as an apprentice', 'designing for colour blindness', 'running better retrospectives', 'hiring without CVs', 'a day in the workshop', 'learning from failed projects'],
    ARRAY['Collect ideas and examples', 'Interview a colleague', 'Write the outline', 'Write a rough first draft', 'Cut the extra words', 'Find a good headline', 'Choose a cover photo', 'Ask someone to proofread it', 'Publish the post', 'Share it on social media']
),
(
    'Answer the complaint about {}',
    'A long-standing customer wrote to us about {}. They deserve a proper apology, an honest explanation and a quick solution.',
    ARRAY['the late furniture delivery', 'the wrong invoice', 'the broken coffee grinder', 'the cancelled appointment', 'the missing parcel', 'the rude phone call', 'the noisy hotel room', 'the double booking', 'the faded curtains', 'the unexpected service fee'],
    ARRAY['Read the whole message carefully', 'Confirm that we received it', 'Look up the customer''s history with us', 'Ask the colleagues involved what happened', 'Decide on fair compensation', 'Write the reply', 'Have a second person read the reply', 'Call the customer', 'Check that the customer is happy with the outcome', 'Note what we should change']
),
(
    'Prepare our stand at {}',
    'We have a small stand at {}. It should look inviting and always have someone there who can answer questions.',
    ARRAY['the spring trade fair', 'the careers day', 'the book fair', 'the farmers'' market', 'the technology expo', 'the wedding fair', 'the Christmas market', 'the food festival', 'the craft fair', 'the university open day'],
    ARRAY['Book the space', 'Read the exhibitor rules', 'Design the banner', 'Order flyers and business cards', 'Plan the staff rota', 'Prepare a way to collect contacts', 'Pack the display and tools', 'Arrange transport', 'Set up the stand', 'Follow up with visitors']
),
(
    'Prepare the performance review for {}',
    'The yearly conversation with {} is coming up. I want to bring concrete examples and leave plenty of time to listen.',
    ARRAY['Elena', 'Marcus', 'Priya', 'Johan', 'Sofia', 'Kwame', 'Beatriz', 'Liam', 'Hana', 'Pavel'],
    ARRAY['Read last year''s goals', 'Collect examples from the year', 'Ask two colleagues for feedback', 'Ask for a self-assessment', 'Write down the strengths first', 'Choose one or two areas to improve', 'Book a private room', 'Hold the conversation', 'Write down the agreed goals', 'Plan the next check-in']
),
(
    'Take stock of {}',
    'The records for {} no longer match what we actually have. Count everything carefully and bring them up to date.',
    ARRAY['the spare parts', 'the kitchen supplies', 'the library books', 'the rental bikes', 'the medical supplies', 'the camera equipment', 'the wine cellar', 'the workshop tools', 'the stage costumes', 'the craft materials'],
    ARRAY['Print the current list', 'Choose a quiet day', 'Ask someone to help', 'Tidy the storage area', 'Count everything twice', 'Mark what is damaged', 'Look for what is missing', 'Correct the records', 'Order what we need to replace', 'Set a date for the next count']
),
(
    'Plan the budget for {}',
    'I need a realistic figure for {}, including the costs people usually forget. The draft goes to finance first.',
    ARRAY['the office renovation', 'the new website', 'the apprentice programme', 'the company anniversary', 'the research project', 'the customer conference', 'the delivery vans', 'the summer festival', 'the museum exhibition', 'the software licences'],
    ARRAY['List every cost we expect', 'Look up what we spent last time', 'Ask for current prices', 'Separate one-time and recurring costs', 'Add a reserve for surprises', 'Check for grants or discounts', 'Build the spreadsheet', 'Review it with finance', 'Cut what is not essential', 'Submit the final version']
),
(
    'Plan a weekend trip to {}',
    'A couple of relaxed days in {} without rushing from sight to sight. Good food matters more than museums.',
    ARRAY['Lisbon', 'Kraków', 'Bruges', 'Tallinn', 'Seville', 'Bologna', 'Ghent', 'Bath', 'Salzburg', 'Valencia'],
    ARRAY['Agree on the dates', 'Compare trains and flights', 'Book the hotel', 'Reserve a table for Saturday night', 'Choose two things to see', 'Download offline maps', 'Check passports and bank cards', 'Ask a neighbour to water the plants', 'Check the weather', 'Pack a small bag']
),
(
    'Make a dentist appointment for {}',
    'It has been far too long since the last check-up for {}. Late afternoon would suit us best.',
    ARRAY['Emma', 'Grandpa', 'Leo', 'Mum', 'Dad', 'the twins', 'Nora', 'Theo', 'Aunt Carol', 'Oscar'],
    ARRAY['Find the insurance card', 'Look up the date of the last visit', 'Check what the insurance covers', 'Call the practice', 'Ask for a late afternoon slot', 'Add it to the family calendar', 'Write down any pain or questions', 'Arrange time off', 'Plan how to get there', 'Book the next check-up']
),
(
    'Paint the {}',
    'The {} looks tired and there are marks all over the walls. A lighter colour should make it feel bigger.',
    ARRAY['living room', 'hallway', 'bedroom', 'nursery', 'kitchen', 'home office', 'guest room', 'bathroom', 'stairwell', 'dining room'],
    ARRAY['Measure the walls', 'Choose the colour', 'Paint a test patch', 'Buy paint, rollers and tape', 'Cover the floor and furniture', 'Fill the holes', 'Wash the walls', 'Tape the edges', 'Paint two coats', 'Clean the brushes']
),
(
    'Plan the birthday party for {}',
    'This year we want to do something nicer than cake on the sofa for {}. About fifteen guests and not too much stress.',
    ARRAY['Mia', 'Grandma', 'Lucas', 'my brother-in-law', 'Sophie', 'Uncle Peter', 'my sister', 'Noah', 'Clara', 'my best friend'],
    ARRAY['Choose the date', 'Write the guest list', 'Pick a place', 'Send the invitations', 'Order the cake', 'Plan the food and drinks', 'Buy the decorations', 'Make a playlist', 'Wrap the present', 'Send thank-you notes']
),
(
    'Join a {} class',
    'I have been talking about trying {} for ages. An evening class close to home would make it easy to keep going.',
    ARRAY['pottery', 'yoga', 'swimming', 'salsa', 'watercolour', 'bouldering', 'photography', 'woodworking', 'boxing', 'sewing'],
    ARRAY['Look for classes nearby', 'Read the reviews', 'Compare prices and times', 'Ask a friend to join', 'Book a trial lesson', 'Check what I need to bring', 'Keep the evening free in my calendar', 'Go to the first class', 'Decide whether to continue', 'Pay for the full course']
),
(
    'Repair {}',
    'We have been ignoring {} for months. It is probably a small job once the right tools are on the table.',
    ARRAY['the dripping tap', 'the squeaky door', 'the loose handrail', 'the wobbly table', 'the garden gate', 'the bathroom fan', 'the broken drawer', 'the sticking window', 'the old bicycle', 'the leaning bookshelf'],
    ARRAY['Find out what is wrong', 'Watch a repair video', 'Check which tools we have', 'Order the spare parts', 'Clear some space to work', 'Take photos before taking it apart', 'Replace the worn part', 'Tighten all the screws', 'Test that it works', 'Put the tools away']
),
(
    'Learn the basics of {}',
    'A little practice every week should be enough to get comfortable with {} by the end of the season. Keeping at it matters more than talent.',
    ARRAY['Italian', 'Portuguese', 'touch typing', 'chess openings', 'sign language', 'playing the ukulele', 'bread baking', 'knitting', 'public speaking', 'bicycle maintenance'],
    ARRAY['Set a realistic goal', 'Find a good beginner course', 'Borrow a book from the library', 'Get what I need to start', 'Keep a fixed time free each week', 'Finish the first lesson', 'Find someone to practise with', 'Keep a short progress log', 'Show someone what I learned', 'Decide what to learn next']
),
(
    'Read {} for book club',
    'Our group discusses {} at the next meeting, and I would like to finish it this time instead of nodding along.',
    ARRAY['Middlemarch', 'Frankenstein', 'Jane Eyre', 'Dracula', 'Great Expectations', 'Pride and Prejudice', 'Don Quixote', 'Moby Dick', 'Anna Karenina', 'The Time Machine'],
    ARRAY['Check the meeting date', 'Buy or borrow a copy', 'Divide the chapters over the weeks', 'Read a few chapters each week', 'Mark my favourite passages', 'Look up unfamiliar words', 'Finish the book', 'Read a little about the author', 'Write down questions for the group', 'Bring snacks to the meeting']
),
(
    'Declutter the {}',
    'There is hardly any space left in the {}. If nobody used something last year, it can go.',
    ARRAY['garage', 'attic', 'wardrobe', 'basement', 'kitchen cupboards', 'bathroom cabinet', 'kids'' room', 'garden shed', 'utility room', 'hall cupboard'],
    ARRAY['Keep a Saturday morning free', 'Get boxes and bags', 'Go through every shelf and box', 'Sort into keep, give away and throw away', 'Wipe the shelves', 'Sell the valuable things online', 'Take donations to the charity shop', 'Drive to the recycling centre', 'Label the boxes', 'Give everything that stays a fixed place']
),
(
    'Plant {} in the garden',
    'The sunny corner by the wall is perfect for {}. With a bit of care we should have something to show the neighbours.',
    ARRAY['tomatoes', 'lavender', 'strawberries', 'runner beans', 'sunflowers', 'raspberries', 'rosemary and thyme', 'courgettes', 'tulips', 'sweet peas'],
    ARRAY['Look up the best time to plant', 'Pull out the weeds', 'Test the soil', 'Buy a bag of compost', 'Pick the varieties at the garden centre', 'Loosen the soil', 'Leave enough space when planting', 'Water everything well', 'Keep the slugs away', 'Set a watering reminder']
),
(
    'Train for {}',
    'I signed up for {} in a brave moment. The plan is to finish with a smile, not to break any records.',
    ARRAY['the city half marathon', 'the charity fun run', 'the lake swim', 'the coastal bike ride', 'the mountain hike', 'the company relay race', 'the sprint triathlon', 'the forest trail run', 'the rowing regatta', 'the obstacle race'],
    ARRAY['Get a quick health check', 'Write a training plan', 'Check my clothes and equipment', 'Do the first easy session', 'Add one longer session a week', 'Plan the rest days', 'Find a training partner', 'Work out what to eat on the day', 'Check the route and start time', 'Arrange a lift home']
),
(
    'Cook {} for friends',
    'Dinner at our place on Saturday, with {} as the main course. One guest is allergic to nuts, so check the ingredients.',
    ARRAY['lasagne', 'mushroom risotto', 'paella', 'Thai green curry', 'ramen', 'beef bourguignon', 'moussaka', 'vegetable tagine', 'pierogi', 'fish tacos'],
    ARRAY['Choose a recipe', 'Confirm how many people are coming', 'Write the shopping list', 'Check the labels for nuts', 'Buy the fresh ingredients', 'Choose the drinks', 'Prepare what I can the night before', 'Set the table', 'Cook the main course', 'Pack leftovers for the guests']
),
(
    'Find a cheaper {}',
    'The price of our current {} went up again. An hour of comparing could save us a nice amount every year.',
    ARRAY['electricity plan', 'phone contract', 'car insurance', 'home insurance', 'internet connection', 'gym membership', 'bank account', 'gas tariff', 'travel insurance', 'streaming subscription'],
    ARRAY['Find the current contract', 'Check the notice period', 'Write down what we really need', 'Use a comparison site', 'Read the small print', 'Ask friends about their experience', 'Call and ask for a better deal', 'Choose the best offer', 'Cancel the old contract', 'Set a reminder for next year']
),
(
    'Choose a new {}',
    'The old {} will not last much longer. I would rather compare calmly now than buy the first one we see.',
    ARRAY['washing machine', 'mattress', 'laptop', 'sofa', 'vacuum cleaner', 'fridge', 'family bike', 'coffee machine', 'dining table', 'lawn mower'],
    ARRAY['Set a budget', 'Decide what size we need', 'List the must-have features', 'Read independent reviews', 'See the favourites in a shop', 'Compare prices', 'Check the warranty', 'Place the order', 'Arrange the delivery', 'Get rid of the old one']
),
(
    'Find a present for {}',
    'I always leave this until the last day. For {} I want something personal that will not end up in a drawer.',
    ARRAY['Mum''s birthday', 'Anna and Ben''s wedding', 'Grandpa''s retirement', 'Julia''s graduation', 'the baby shower', 'our anniversary', 'Dad''s birthday', 'the teacher''s farewell', 'my godson''s christening', 'the office gift exchange'],
    ARRAY['Set a spending limit', 'Think back to any hints', 'Ask around for ideas', 'Make a shortlist', 'Choose the present', 'Order it in time', 'Keep the receipt', 'Buy wrapping paper', 'Write the card', 'Wrap it the evening before']
),
(
    'Take {} to the vet',
    'A check-up for {} is overdue, and the appetite has not been great lately. Better to ask once too often.',
    ARRAY['Luna the cat', 'Rocky the beagle', 'Bella the rabbit', 'Simba the kitten', 'Coco the parrot', 'Biscuit the guinea pig', 'Milo the puppy', 'Shadow the greyhound', 'Hazel the hamster', 'Ziggy the tortoise'],
    ARRAY['Call the practice', 'Find the health record', 'Write down what has changed', 'Note the current food and medicine', 'Check the pet insurance', 'Plan how to get there', 'Bring a favourite treat', 'Ask about the right diet', 'Pick up the medicine', 'Book the next visit']
),
(
    'Sort out the paperwork for {}',
    'The deadline for {} is closer than it looks. Gather everything in one folder and send it off in one go.',
    ARRAY['the tax return', 'the parental allowance', 'the passport renewal', 'the car registration', 'the new lease', 'the school enrolment', 'the pension application', 'the residence permit', 'the building permit', 'the student loan'],
    ARRAY['Check the deadline', 'Download the forms', 'List the missing documents', 'Make copies', 'Fill in the forms', 'Ask about anything unclear', 'Sign where needed', 'Scan the complete set', 'Send it off', 'File the confirmation']
),
(
    'Help {} move house',
    'I promised to help {} move at the end of the month. It goes faster with a plan and enough coffee.',
    ARRAY['my brother', 'Lena', 'our neighbours', 'my grandparents', 'my cousin', 'Felix and Amy', 'my parents', 'Samira', 'an old colleague', 'my former flatmate'],
    ARRAY['Confirm the date', 'Collect moving boxes', 'Reserve a van', 'Ask two more friends to help', 'Pack the fragile things', 'Take the furniture apart', 'Load the van', 'Put the beds together first', 'Sweep the empty rooms', 'Order pizza for everyone']
),
(
    'Plan a camping trip to {}',
    'A few nights in a tent in {} with no laptop. We need a campsite with showers and at least one dry evening.',
    ARRAY['the Lake District', 'the Black Forest', 'the Dolomites', 'the Tatra Mountains', 'the Scottish Highlands', 'the Pyrenees', 'the Ardennes', 'the Swedish archipelago', 'the Bavarian Alps', 'Brittany'],
    ARRAY['Choose the campsite', 'Reserve a pitch', 'Check the tent for holes', 'Test the stove', 'Borrow a warmer sleeping bag', 'Plan simple meals', 'Pick two hikes', 'Refill the first aid kit', 'Pack the rain gear', 'Check the forecast the day before']
),
(
    'Digitise {}',
    'It would be a shame to lose {}. A digital copy is safe and easy to share with the whole family.',
    ARRAY['the family photo albums', 'Grandpa''s letters', 'the old cassette tapes', 'the holiday slides', 'the children''s drawings', 'the wedding videos', 'Grandma''s recipes', 'the vinyl collection', 'the old school reports', 'the home movies'],
    ARRAY['Gather everything in one place', 'Wipe off the dust', 'Find the right equipment', 'Do a small test', 'Make the digital copies', 'Check the quality', 'Name the files clearly', 'Keep a backup somewhere else', 'Share the copies with the family', 'Store the originals safely']
),
(
    'Volunteer at {}',
    'I want to give a few hours a month to {}. Something regular and local rather than a one-off.',
    ARRAY['the food bank', 'the animal shelter', 'the community garden', 'the school library', 'the toy library', 'the repair café', 'the homeless shelter', 'the youth club', 'the local hospice', 'the literacy project'],
    ARRAY['Read about what they need', 'Write to the coordinator', 'Go to the information evening', 'Fill in the volunteer form', 'Arrange the background check', 'Agree on the hours', 'Put the shifts in my calendar', 'Do the introduction', 'Go to the first shift', 'Ask a friend to come along']
),
(
    'Build {}',
    'I could buy one, but I would rather make {} myself from leftover wood. Simple, sturdy and made to last.',
    ARRAY['a raised garden bed', 'a bookshelf for the hallway', 'a tree house', 'a bird feeder', 'a workbench', 'a shoe rack', 'a sandpit', 'a wooden planter', 'a spice rack', 'a compost bin'],
    ARRAY['Sketch the design', 'Measure the space', 'List the materials', 'Buy the missing wood and screws', 'Borrow a circular saw', 'Cut the pieces', 'Sand the edges', 'Put it together', 'Paint or oil the wood', 'Sweep up the sawdust']
),
(
    'Save up for {}',
    'If we put a little aside every month, {} is realistic without touching the emergency fund.',
    ARRAY['a trip to Japan', 'a new kitchen', 'an electric car', 'a deposit on a flat', 'a proper camera', 'a year off', 'a piano', 'a campervan', 'a big wedding', 'solar power on the roof'],
    ARRAY['Work out the full cost', 'Set a target date', 'Look at last month''s spending', 'Cancel unused subscriptions', 'Open a separate savings account', 'Set up a standing order', 'Sell things we no longer need', 'Cook at home more often', 'Check the progress every month', 'Celebrate the halfway point']
),
(
    'Help with the school project about {}',
    'The poster about {} is due soon and so far there is only a title. I help with the planning, the kids do the work.',
    ARRAY['volcanoes', 'the Romans', 'the solar system', 'honeybees', 'renewable energy', 'the Vikings', 'the water cycle', 'dinosaurs', 'ancient Egypt', 'the rainforest'],
    ARRAY['Read the instructions from the teacher', 'Pick three main questions', 'Visit the library', 'Choose pictures to print', 'Draw the layout', 'Write the short texts', 'Build a small model', 'Check the spelling', 'Practise the talk', 'Get everything to school in one piece']
),
(
    'Set up {}',
    'The box with {} has been standing in the hallway since last week. Get it working and write the password down somewhere safe.',
    ARRAY['the new router', 'the smart thermostat', 'Dad''s tablet', 'the home printer', 'the baby monitor', 'the security camera', 'the robot vacuum', 'the new television', 'Grandma''s phone', 'the sprinkler timer'],
    ARRAY['Unpack it and check the parts', 'Read the quick start guide', 'Find a good place for it', 'Plug it in', 'Connect it to the internet', 'Install the updates', 'Choose a strong password', 'Check the privacy settings', 'Show everyone how it works', 'Keep the box and the receipt']
);

WITH drafts AS MATERIALIZED (
    SELECT
        replace(task_kinds.name, '{}', subject) AS name,
        replace(task_kinds.description, '{}', subject) AS description,
        now() - random() * (now() - (now() - interval '6 months')) AS inserted_on,
        random() AS status_roll
    FROM task_kinds
    CROSS JOIN unnest(task_kinds.subjects) AS subject
),
drafts_with_status AS (
    SELECT
        name,
        description,
        inserted_on,
        CASE
            WHEN status_roll < 0.35 THEN 'new'
            WHEN status_roll < 0.60 THEN 'in_progress'
            WHEN status_roll < 0.90 THEN 'done'
            ELSE 'deleted'
        END AS status
    FROM drafts
)
INSERT INTO tasks (name, description, status, inserted_on, updated_on)
SELECT
    name,
    description,
    status,
    inserted_on,
    CASE
        WHEN status = 'new' THEN inserted_on
        ELSE inserted_on + random() * least(now() - inserted_on, interval '30 days')
    END
FROM drafts_with_status
ORDER BY inserted_on;

WITH checklist_sizes AS MATERIALIZED (
    SELECT
        tasks.id AS task_id,
        tasks.status,
        tasks.inserted_on,
        tasks.updated_on,
        task_kinds.steps,
        random(5, 10) AS item_count
    FROM task_kinds
    CROSS JOIN unnest(task_kinds.subjects) AS subject
    JOIN tasks ON tasks.name = replace(task_kinds.name, '{}', subject)
),
checklists AS MATERIALIZED (
    SELECT
        *,
        CASE status
            WHEN 'new' THEN (random() < 0.2)::integer
            WHEN 'in_progress' THEN random(1, item_count - 1)
            WHEN 'done' THEN item_count
            ELSE random(0, item_count)
        END AS checked_count
    FROM checklist_sizes
),
shuffled_steps AS (
    SELECT
        checklists.*,
        step,
        step_order,
        row_number() OVER (PARTITION BY task_id ORDER BY random()) AS draw
    FROM checklists
    CROSS JOIN unnest(steps) WITH ORDINALITY AS kind_steps (step, step_order)
),
items AS (
    SELECT
        *,
        row_number() OVER (PARTITION BY task_id ORDER BY step_order) AS position
    FROM shuffled_steps
    WHERE draw <= item_count
)
INSERT INTO checklist_items (task_id, name, is_checked, inserted_on, updated_on)
SELECT
    task_id,
    step,
    position <= checked_count,
    inserted_on,
    CASE
        WHEN position <= checked_count
            THEN inserted_on + (updated_on - inserted_on) * (position::double precision / checked_count)
        ELSE inserted_on
    END
FROM items
ORDER BY task_id, position;

COMMIT;
