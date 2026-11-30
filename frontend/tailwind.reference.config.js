
    export default {
      content: ['./src/features/home/reference/**/*.{html,js}'],
 theme: {
        extend: {
          fontFamily: {
            display: ['"Plus Jakarta Sans"', 'system-ui', 'sans-serif'],
            sans: ['"Inter"', '"Plus Jakarta Sans"', 'system-ui', 'sans-serif'],
          },
          colors: {
            alabaster: '#FAFBF8',
            meadow: '#F1F5EC',
            crispborder: '#DCE5D8',
            pine: {
              950: '#0C1D14',
              900: '#0F2419',
              850: '#10261B',
              800: '#163324',
              700: '#173525',
            },
            slateink: '#465B4E',
            mutedink: '#6F8477',
            botanical: {
              DEFAULT: '#1F6E43',
              soft: '#E5F3EA',
            },
            laketeal: {
              DEFAULT: '#157A74',
              soft: '#E4F5F3',
            },
            sunrise: {
              DEFAULT: '#E59524',
              dark: '#B86E0B',
              soft: '#FFF5E4',
              gold: '#F4B852',
            },
            brandlime: {
              DEFAULT: '#B8F255',
              hover: '#C9FA73',
            },
          },
          boxShadow: {
            'card-soft': '0 18px 40px -14px rgba(15, 36, 25, 0.09)',
            'card-hover': '0 26px 56px -16px rgba(15, 36, 25, 0.16)',
            'pine-deep': '0 28px 64px -18px rgba(12, 29, 20, 0.34)',
            'lime-pill': '0 12px 28px -8px rgba(184, 242, 85, 0.58)',
          },
        },
      },
    };
  