"""
Django settings for the CAMHOTEL project.
"""

from pathlib import Path
import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, False),
)
environ.Env.read_env(BASE_DIR / '.env')

SECRET_KEY = env('SECRET_KEY', default='django-insecure-change-me-in-.env')

DEBUG = env('DEBUG')

ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=['localhost', '127.0.0.1'])


# Application definition

INSTALLED_APPS = [
    'jazzmin',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.postgres',

    # third-party
    'rest_framework',
    'crispy_forms',
    'crispy_bootstrap5',
    'simple_history',

    # CAMHOTEL apps
    'apps.accounts',
    'apps.rooms',
    'apps.guests',
    'apps.bookings',
    'apps.payments',
    'apps.dashboard',
    'apps.reports',
    'apps.housekeeping',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'apps.guests.middleware.GuestAuthMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'simple_history.middleware.HistoryRequestMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'camhotel.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'camhotel.wsgi.application'


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

DATABASES = {
    'default': env.db(
        'DATABASE_URL',
        default='postgres://camhotel:camhotel@localhost:5432/camhotel'
    )
}


# Custom user model

AUTH_USER_MODEL = 'accounts.User'


# Password validation

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# Internationalization

LANGUAGE_CODE = 'en-us'
TIME_ZONE = env('TIME_ZONE', default='Asia/Phnom_Penh')
USE_I18N = True
USE_TZ = True


# Static & media files

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# Auth redirects

LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'dashboard:home'
LOGOUT_REDIRECT_URL = 'accounts:login'


# django-crispy-forms

CRISPY_ALLOWED_TEMPLATE_PACKS = 'bootstrap5'
CRISPY_TEMPLATE_PACK = 'bootstrap5'


# Django REST Framework

REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
}


# Bakong KHQR
# Register for a developer token at https://api-bakong.nbc.gov.kh/register
# Note: the installed `bakong-khqr` client picks its API host from the token
# itself (a Relay token starting with "rbk" routes to the Bakong Relay
# service; any other non-empty token routes to api-bakong.nbc.gov.kh), so
# there is no separate sandbox/production URL setting to configure here.
BAKONG_TOKEN = env('BAKONG_TOKEN', default='')
BAKONG_ACCOUNT_ID = env('BAKONG_ACCOUNT_ID', default='')  # e.g. someone@nbc
BAKONG_MERCHANT_NAME = env('BAKONG_MERCHANT_NAME', default='CAMHOTEL')
BAKONG_MERCHANT_CITY = env('BAKONG_MERCHANT_CITY', default='Phnom Penh')


# django-jazzmin (AdminLTE-based theme for /admin/)

JAZZMIN_SETTINGS = {
    'site_title': 'CAMHOTEL Admin',
    'site_header': 'CAMHOTEL',
    'site_brand': 'CAMHOTEL',
    'site_logo': None,
    'login_logo': None,
    'site_icon': None,
    'welcome_sign': 'Welcome to the CAMHOTEL admin panel',
    'copyright': 'CAMHOTEL',
    'search_model': ['guests.Guest', 'bookings.Booking'],
    'user_avatar': None,

    'topmenu_links': [
        {'name': 'Staff Dashboard', 'url': 'dashboard:home'},
        {'name': 'Bookings', 'url': 'bookings:list'},
        {'name': 'View Site', 'url': 'public:home', 'new_window': True},
        {'model': 'accounts.user'},
    ],
    'usermenu_links': [
        {'name': 'View site', 'url': 'public:home', 'new_window': True},
    ],

    'show_sidebar': True,
    'navigation_expanded': True,
    'order_with_respect_to': [
        'accounts', 'rooms', 'guests', 'bookings', 'payments', 'housekeeping', 'auth',
    ],

    'icons': {
        'auth': 'fas fa-users-cog',
        'auth.Group': 'fas fa-users',
        'accounts.User': 'fas fa-user-tie',
        'rooms.RoomType': 'fas fa-door-open',
        'rooms.Room': 'fas fa-bed',
        'rooms.RatePlan': 'fas fa-tags',
        'guests.Guest': 'fas fa-user-friends',
        'guests.GuestAccount': 'fas fa-user-lock',
        'bookings.Reservation': 'fas fa-book',
        'bookings.Booking': 'fas fa-calendar-check',
        'payments.Invoice': 'fas fa-file-invoice-dollar',
        'payments.Payment': 'fas fa-credit-card',
        'housekeeping.HousekeepingTask': 'fas fa-broom',
        'housekeeping.MaintenanceTicket': 'fas fa-tools',
    },
    'default_icon_parents': 'fas fa-chevron-circle-right',
    'default_icon_children': 'fas fa-circle',

    'related_modal_active': True,
    'changeform_format': 'horizontal_tabs',
    'show_ui_builder': False,
}

JAZZMIN_UI_TWEAKS = {
    'navbar_small_text': False,
    'footer_small_text': False,
    'body_small_text': False,
    'brand_small_text': False,
    'brand_colour': 'navbar-success',
    'accent': 'accent-success',
    'navbar': 'navbar-success navbar-dark',
    'no_navbar_border': True,
    'navbar_fixed': True,
    'layout_boxed': False,
    'footer_fixed': False,
    'sidebar_fixed': True,
    'sidebar': 'sidebar-dark-success',
    'sidebar_nav_small_text': False,
    'sidebar_disable_expand': False,
    'sidebar_nav_child_indent': True,
    'sidebar_nav_compact_style': False,
    'sidebar_nav_legacy_style': False,
    'sidebar_nav_flat_style': True,
    'theme': 'flatly',
    'dark_mode_theme': None,
    'button_classes': {
        'primary': 'btn-success',
        'secondary': 'btn-secondary',
        'info': 'btn-info',
        'warning': 'btn-warning',
        'danger': 'btn-danger',
        'success': 'btn-success',
    },
}
