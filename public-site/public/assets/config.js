/* Site-wide configuration for The Boyds Business Group.
 *
 * PHONE LINE: to turn the phone line on across the whole site, set `phone`
 * (E.164, for example "+15555550123") and `phoneDisplay` (for example
 * "(555) 555-0123") for each business that should show it. While `phone` is
 * null, every page shows "Phone line opening soon" instead of a number.
 * The phone line is answered by an AI assistant.
 *
 * FAQ entries feed the chat widget's quick-reply chips and its offline
 * fallback answers. Keep them to facts that are on the site.
 */
window.BBG = {
  email: "theboydsbusinessgroup@gmail.com",
  businesses: {
    group: {
      name: "The Boyds Business Group",
      phone: null,
      phoneDisplay: null,
      faq: [
        { q: "Who runs this?", a: "Eric Boyd, a bartender with 15 years in craft cocktails and fine dining. He builds pricing workbooks and content tools for small service businesses." },
        { q: "Where can I buy the templates?", a: "The templates are sold on our Gumroad store at https://boydsbusiness.gumroad.com. Each one is a digital download." },
        { q: "What is the 30-Day Social Content Pack?", a: "A one-time $49 pack for small businesses: 10 posts, 10 captions, 10 hooks, 5 promo ideas, 5 Google Business Profile posts and a 30-day calendar. It is produced with AI and fixed in scope." },
        { q: "Is Revenue Recovery open?", a: "Revenue Recovery is a pilot for home-service companies, contractors and other appointment- or quote-driven businesses. Pricing is agreed in writing before any work starts." },
        { q: "Is a person or an AI answering?", a: "This chat is an AI assistant. It can make mistakes. For anything important, email theboydsbusinessgroup@gmail.com." }
      ]
    },
    content: {
      name: "Social Content Pack",
      phone: null,
      phoneDisplay: null,
      faq: [
        { q: "What is included?", a: "10 posts, 10 captions, 10 hooks, 5 promo ideas, 5 Google Business Profile posts and a 30-day calendar." },
        { q: "How much does it cost?", a: "$49, one time. An optional refresh is $29 per month." },
        { q: "Who writes it?", a: "The pack is produced with AI and is fixed in scope." },
        { q: "How do I order?", a: "Ordering and checkout are at https://productized-ai-service.vercel.app." },
        { q: "What is the monthly refresh?", a: "An optional $29 per month refresh of the pack." }
      ]
    },
    templates: {
      name: "Templates",
      phone: null,
      phoneDisplay: null,
      faq: [
        { q: "What do I get?", a: "One editable .xlsx workbook with a Start Here tab and a fictional example row. It is a digital download, with no physical item." },
        { q: "Do the workbooks use macros or a subscription?", a: "No. There are no macros and no subscription." },
        { q: "What do the cell colors mean?", a: "In the Mobile Bartending workbook, blue cells are inputs and green cells calculate." },
        { q: "What does it cost?", a: "Prices range from $12 to $29 depending on the template. The Mobile Bartending Profit + Booking OS is $29, and most others are $19." },
        { q: "Does it work in Google Sheets?", a: "The Mobile Bartending workbook works in Excel, Google Sheets and Numbers. Google Sheets import is verified only for that workbook." },
        { q: "Is this tax or financial advice?", a: "No. These are planning tools, not accounting, tax, legal or financial advice, and they do not guarantee revenue or profit. One buyer, one business, no resale." }
      ]
    },
    bar: {
      name: "Behind the Bar",
      phone: null,
      phoneDisplay: null,
      faq: [
        { q: "What do you sell?", a: "One Bottle at a Time, a 51-page PDF home-bar guide ($9), and the Holiday Cocktail Party Menu Kit ($12)." },
        { q: "What is in the Holiday Cocktail Party Menu Kit?", a: "A 16-page printable PDF, editable Word menus and an Excel batch and shopping calculator. It has 3 menus and 12 recipes, including zero-proof." },
        { q: "Is there something for working bartenders?", a: "Yes. The Mobile Bartending Profit + Booking OS is $29. It is an Excel workbook with an event quote calculator, liquor planner, bookings pipeline, event profit log and dashboard." },
        { q: "Do you offer event bartending?", a: "No. Boyd's Bar event bartending is closed, so we do not take bookings or events." },
        { q: "Where do I buy?", a: "On our Gumroad store at https://boydsbusiness.gumroad.com." }
      ]
    },
    recovery: {
      name: "Revenue Recovery",
      phone: null,
      phoneDisplay: null,
      faq: [
        { q: "What do you do?", a: "We identify revenue you are already leaving on the table and help recover it." },
        { q: "Who is it for?", a: "Home-service companies, contractors and other appointment- or quote-driven businesses." },
        { q: "Is this a finished service?", a: "No. It is a pilot." },
        { q: "How much does it cost?", a: "Pricing is agreed in writing before any work starts." },
        { q: "How do I start?", a: "Use the form to request a revenue leak review." },
        { q: "How does outreach work?", a: "Outreach is consent-based, and opt-outs are honoured." }
      ]
    },
    eventmatch: {
      name: "EventMatch",
      phone: null,
      phoneDisplay: null,
      faq: [
        { q: "What is EventMatch?", a: "An event marketplace where vendors set their rules and AI handles intake, matching and quotes. Set the rules. Let AI run the business." },
        { q: "Is it open?", a: "Not yet. It is pre-launch, with vendor-first early access." },
        { q: "How do I get early access?", a: "Use the early-access form on this page." },
        { q: "Who is it for first?", a: "Vendors. Early access is vendor-first." }
      ]
    },
    flyer: {
      name: "Flyer Design",
      phone: null,
      phoneDisplay: null,
      faq: [
        { q: "What do I get?", a: "A one-page business flyer as a print-ready PDF plus a web PNG or JPG." },
        { q: "How much is it?", a: "$99, and it includes 1 revision." },
        { q: "How long does it take?", a: "3 business days." },
        { q: "Can I order now?", a: "Not yet. We are not taking orders yet. Use the early-access form to be told when it opens." }
      ]
    },
    estate: {
      name: "Digital Estate Protection",
      phone: null,
      phoneDisplay: null,
      faq: [
        { q: "What is it?", a: "A planned AI-monitoring subscription for households." },
        { q: "Is it available?", a: "No. There is no live product yet and no pricing." },
        { q: "Is this financial or legal advice?", a: "No. It is not investment, financial or legal advice." },
        { q: "Does it guarantee security?", a: "No. It is not a guarantee of cybersecurity or identity-theft prevention." }
      ]
    }
  }
};
