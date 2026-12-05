// Bekræftede bookinger. Tilføj kun ophold, brugeren har bekræftet.
// Fra/til er ankomst og afrejse. Ingen bookingnumre eller personoplysninger her.
window.tripBookings = {
  'c-a1-kaikoura': {
    base: 20, from: '2026-11-15', until: '2026-11-16',
    task: 'book-a1-20261115', adults: 1, total: 45
  },
  'camp-godley': {
    base: 19, from: '2026-11-16', until: '2026-11-17',
    task: 'book-godley-20261116', adults: 1, total: 18
  },
  'camp-day-1': {
    base: 1, from: '2026-11-17', until: '2026-11-18',
    task: 't0r-20261113', adults: 2, total: 40
  },
  'camp-day-3': {
    base: 3, from: '2026-11-19', until: '2026-11-20',
    task: 'book-pearson-20261113', adults: 2, total: 30
  },
  'c-hans-bay': {
    base: 4, from: '2026-11-20', until: '2026-11-21',
    task: 'book-pass-20261113'
  },
  'c-franz': {
    base: 5, from: '2026-11-21', until: '2026-11-23',
    task: 'book-otto-franz-20261113'
  },
  'camp-day-5': {
    base: 6, from: '2026-11-23', until: '2026-11-24',
    task: 't6-20261113'
  },
  'camp-day-7': {
    base: 7, from: '2026-11-24', until: '2026-11-25',
    task: 't7-20261113'
  },
  'camp-day-8': {
    base: 8, from: '2026-11-25', until: '2026-11-27',
    task: 't8-20261113', adults: 2, total: 140
  },
  'c-wharariki': {
    base: 9, from: '2026-11-27', until: '2026-11-28',
    task: 'book-wharariki-20261113'
  },
  'c-nelson-top10': {
    base: 22, from: '2026-11-28', until: '2026-11-29',
    task: 'book-nelson-top10-20261125', adults: 2
  },
  'c-mistletoe': {
    base: 10, from: '2026-11-29', until: '2026-11-30',
    task: 'book-mistletoe-20261113', adults: 2, total: 48
  },
  'c-waikawa': {
    base: 21, from: '2026-11-30', until: '2026-12-01',
    task: 'book-waikawa-20261128', adults: 2, total: 46.13
  },
  'camp-day-13': {
    base: 11, from: '2026-12-01', until: '2026-12-02',
    task: 't10-20261113'
  },
  'camp-day-14': {
    base: 12, from: '2026-12-02', until: '2026-12-03',
    task: 'none-waiinu-first-come'
  },
  'camp-day-15': {
    base: 13, from: '2026-12-03', until: '2026-12-04',
    task: 'book-fitzroy-20261130', adults: 2, total: 62.53
  }
};

// Tidligere reservationer; opholdene svarer ikke til den ændrede rute.
// Ingen afbestilling, ændring eller refundering er bekræftet.
window.tripPreviousBookings = {
  'camp-whangamomona': {
    base: 23, from: '2026-12-04', until: '2026-12-05',
    task: 't11-20261113', adults: 2, note: 'NZ$20 for to, betales ved ankomst'
  },
  'camp-day-17': {
    base: 14, from: '2026-12-05', until: '2026-12-07',
    task: 't12-20261113', adults: 2, total: 72
  }
};
