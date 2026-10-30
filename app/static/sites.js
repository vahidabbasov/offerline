"use strict";

// Where people find jobs. `search` is a link with {q} (what), {l} (where) and {r} (miles) filled in from the
// Job Sources search box; sites without one open at their own search page. `paste` marks sites whose
// job links Offerline can't read, so people know to paste the description when adding a job.
// `url`, when given alongside `search`, is where the link goes while the search box is empty.
const SITE_CATEGORIES = [
  ["all", "All sites"],
  ["favorites", "Favorites"],
  ["general", "Big job boards"],
  ["remote", "Remote"],
  ["government", "Government"],
  ["healthcare", "Healthcare"],
  ["tech", "Tech"],
  ["hourly", "Hourly & retail"],
  ["entry", "Students & first jobs"],
  ["education", "Education"],
  ["hospitality", "Hospitality"],
  ["veterans", "Veterans & clearance"],
  ["startups", "Startups"],
  ["freelance", "Freelance & gig"],
  ["nonprofit", "Nonprofit"],
];

const SITE_MARKETS = [["all", "Everywhere"], ["us", "US"], ["ca", "Canada"], ["uk", "UK"], ["global", "Worldwide"]];

const JOB_SITES = [
  { id: "indeed", name: "Indeed", color: "#2557A7", markets: ["us", "global"], cats: ["general", "hourly", "entry", "healthcare"],
    about: "The biggest job board, with almost every kind of job.", search: "https://www.indeed.com/jobs?q={q}&l={l}&radius={r}", paste: true },
  { id: "linkedin", name: "LinkedIn Jobs", color: "#0A66C2", markets: ["us", "ca", "uk", "global"], cats: ["general", "tech", "startups"],
    about: "Office and professional jobs, and a way to reach recruiters directly.", search: "https://www.linkedin.com/jobs/search/?keywords={q}&location={l}&distance={r}", paste: true },
  { id: "google", name: "Google Jobs", color: "#1A73E8", markets: ["us", "ca", "uk", "global"], cats: ["general"],
    about: "Gathers postings from many job sites and company pages into one search.", search: "https://www.google.com/search?q={q}+jobs+{l}&ibp=htl;jobs", url: "https://www.google.com/search?q=jobs&ibp=htl;jobs" },
  { id: "glassdoor", name: "Glassdoor", color: "#0CAA41", markets: ["us", "ca", "uk", "global"], cats: ["general"],
    about: "Jobs plus employee reviews and real salary reports for each company.", search: "https://www.glassdoor.com/Job/jobs.htm?sc.keyword={q}", paste: true },
  { id: "ziprecruiter", name: "ZipRecruiter", color: "#249E59", markets: ["us", "ca", "uk"], cats: ["general", "hourly"],
    about: "Large US board with quick one-click applications.", search: "https://www.ziprecruiter.com/jobs-search?search={q}&location={l}&radius={r}", paste: true },
  { id: "simplyhired", name: "SimplyHired", color: "#0E7C86", markets: ["us"], cats: ["general", "hourly"],
    about: "Pulls listings from across the web, good for local jobs.", search: "https://www.simplyhired.com/search?q={q}&l={l}" },
  { id: "monster", name: "Monster", color: "#6E46AE", markets: ["us"], cats: ["general"],
    about: "One of the oldest US job boards, strong for mid-career roles.", search: "https://www.monster.com/jobs/search?q={q}&where={l}", paste: true },
  { id: "careerbuilder", name: "CareerBuilder", color: "#0071BC", markets: ["us"], cats: ["general"],
    about: "Long-running US board with many large employers.", search: "https://www.careerbuilder.com/jobs?keywords={q}&location={l}" },

  { id: "weworkremotely", name: "We Work Remotely", color: "#1F2A44", markets: ["global"], cats: ["remote", "tech"],
    about: "One of the largest remote-only boards: support, design, sales and tech.", search: "https://weworkremotely.com/remote-jobs/search?term={q}" },
  { id: "remotive", name: "Remotive", color: "#3F51B5", markets: ["global"], cats: ["remote", "tech"],
    about: "Hand-checked remote jobs, mostly at tech companies.", url: "https://remotive.com/remote-jobs" },
  { id: "remoteok", name: "Remote OK", color: "#FF4742", markets: ["global"], cats: ["remote", "tech"],
    about: "Remote jobs worldwide, many with salary ranges shown.", url: "https://remoteok.com/" },
  { id: "workingnomads", name: "Working Nomads", color: "#00A3A3", markets: ["global"], cats: ["remote"],
    about: "Remote jobs sorted by field, from admin to marketing.", url: "https://www.workingnomads.com/jobs" },
  { id: "flexjobs", name: "FlexJobs", color: "#F48024", markets: ["us", "global"], cats: ["remote"], paid: true,
    about: "Screened remote, part-time and flexible jobs. Paid membership.", url: "https://www.flexjobs.com/" },

  { id: "usajobs", name: "USAJOBS", color: "#112E51", markets: ["us"], cats: ["government"],
    about: "The official site for US federal government jobs.", search: "https://www.usajobs.gov/Search/Results?k={q}&l={l}" },
  { id: "governmentjobs", name: "GovernmentJobs", color: "#0B5394", markets: ["us"], cats: ["government"],
    about: "State, county and city government jobs across the US.", search: "https://www.governmentjobs.com/jobs?keyword={q}&location={l}" },
  { id: "jobbank", name: "Job Bank", color: "#AF3C43", markets: ["ca"], cats: ["government", "general"],
    about: "The Government of Canada's job board, for all of Canada.", search: "https://www.jobbank.gc.ca/jobsearch/jobsearch?searchstring={q}&locationstring={l}" },
  { id: "findajob", name: "Find a job (GOV.UK)", color: "#0B0C0C", markets: ["uk"], cats: ["government", "general"],
    about: "The UK government's free job search service.", search: "https://findajob.dwp.gov.uk/search?q={q}&w={l}" },

  { id: "clearancejobs", name: "ClearanceJobs", color: "#1B3A5C", markets: ["us"], cats: ["veterans", "government", "tech"],
    about: "Jobs that need a security clearance, from Public Trust to TS/SCI.", search: "https://www.clearancejobs.com/jobs?keywords={q}" },
  { id: "militarycom", name: "Military.com Jobs", color: "#4B5320", markets: ["us"], cats: ["veterans"],
    about: "Veteran-friendly employers, plus a tool that turns military jobs into civilian ones.", url: "https://www.military.com/veteran-jobs" },
  { id: "hireheroes", name: "Hire Heroes USA", color: "#C8102E", markets: ["us"], cats: ["veterans"],
    about: "Free one-on-one job search coaching for veterans and military spouses.", url: "https://www.hireheroesusa.org/" },

  { id: "vivian", name: "Vivian Health", color: "#7B61FF", markets: ["us"], cats: ["healthcare"],
    about: "Nursing and allied health jobs, including travel nursing, with pay shown up front.", url: "https://www.vivian.com/" },
  { id: "healthecareers", name: "Health eCareers", color: "#00857C", markets: ["us"], cats: ["healthcare"],
    about: "Jobs for nurses, doctors, techs and healthcare staff.", url: "https://www.healthecareers.com/" },

  { id: "dice", name: "Dice", color: "#CC0000", markets: ["us"], cats: ["tech"],
    about: "Tech jobs: IT, software, data, networking and support.", search: "https://www.dice.com/jobs?q={q}&location={l}" },
  { id: "builtin", name: "Built In", color: "#2F4BDB", markets: ["us"], cats: ["tech", "startups"],
    about: "Tech and startup jobs in major US cities, with company profiles.", search: "https://builtin.com/jobs?search={q}" },
  { id: "wellfound", name: "Wellfound", color: "#111111", markets: ["us", "global"], cats: ["startups", "tech", "remote"],
    about: "Startup jobs with salary and equity shown. Formerly AngelList Talent.", url: "https://wellfound.com/jobs" },
  { id: "workatastartup", name: "Work at a Startup", color: "#F26522", markets: ["us", "global"], cats: ["startups", "tech"],
    about: "Jobs at Y Combinator startups; apply once to many companies.", url: "https://www.workatastartup.com/" },

  { id: "snagajob", name: "Snagajob", color: "#1B9C85", markets: ["us"], cats: ["hourly", "entry"],
    about: "Hourly and shift work: retail, restaurants, warehouses and more.", search: "https://www.snagajob.com/search?q={q}&w={l}" },
  { id: "instawork", name: "Instawork", color: "#4C2BE0", markets: ["us", "ca"], cats: ["hourly", "hospitality", "freelance"],
    about: "Pick up paid shifts in hospitality, warehouses and events.", url: "https://www.instawork.com/" },

  { id: "handshake", name: "Handshake", color: "#D7FF4D", ink: "#1A1A1A", markets: ["us", "uk"], cats: ["entry"],
    about: "Internships and first jobs for students and recent graduates.", url: "https://joinhandshake.com/" },

  { id: "schoolspring", name: "SchoolSpring", color: "#2E7D32", markets: ["us"], cats: ["education"],
    about: "Teaching and school staff jobs at US schools and districts.", url: "https://www.schoolspring.com/" },
  { id: "higheredjobs", name: "HigherEdJobs", color: "#003A70", markets: ["us"], cats: ["education"],
    about: "Jobs at colleges and universities, faculty and staff.", url: "https://www.higheredjobs.com/" },

  { id: "hcareers", name: "Hcareers", color: "#E4002B", markets: ["us"], cats: ["hospitality"],
    about: "Hotel, restaurant and hospitality management jobs.", url: "https://www.hcareers.com/" },
  { id: "culinaryagents", name: "Culinary Agents", color: "#222222", markets: ["us"], cats: ["hospitality"],
    about: "Restaurant jobs, from line cook to general manager.", url: "https://culinaryagents.com/" },

  { id: "upwork", name: "Upwork", color: "#14A800", markets: ["global"], cats: ["freelance", "remote"],
    about: "Freelance projects in writing, design, admin, tech and more.", search: "https://www.upwork.com/nx/search/jobs/?q={q}" },

  { id: "idealist", name: "Idealist", color: "#5D3EBC", markets: ["us", "global"], cats: ["nonprofit"],
    about: "Jobs, internships and volunteering at nonprofits.", search: "https://www.idealist.org/en/jobs?q={q}" },

  { id: "indeedca", name: "Indeed Canada", color: "#2557A7", markets: ["ca"], cats: ["general", "hourly"],
    about: "Indeed's Canadian site, for jobs across Canada.", search: "https://ca.indeed.com/jobs?q={q}&l={l}", paste: true },
  { id: "reed", name: "Reed", color: "#CC0033", markets: ["uk"], cats: ["general"],
    about: "One of the UK's largest job sites.", url: "https://www.reed.co.uk/jobs" },
  { id: "totaljobs", name: "Totaljobs", color: "#5A2D82", markets: ["uk"], cats: ["general"],
    about: "Big UK job board across most fields.", url: "https://www.totaljobs.com/" },
];
