import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_en.dart';
import 'app_localizations_ko.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'generated/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
      : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations? of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations);
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
    delegate,
    GlobalMaterialLocalizations.delegate,
    GlobalCupertinoLocalizations.delegate,
    GlobalWidgetsLocalizations.delegate,
  ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('en'),
    Locale('ko')
  ];

  /// No description provided for @appTitle.
  ///
  /// In en, this message translates to:
  /// **'Art Commons TV'**
  String get appTitle;

  /// No description provided for @appTagline.
  ///
  /// In en, this message translates to:
  /// **'Free Public Domain Art for Your Wall'**
  String get appTagline;

  /// No description provided for @feedForYou.
  ///
  /// In en, this message translates to:
  /// **'For You'**
  String get feedForYou;

  /// No description provided for @feedFavorites.
  ///
  /// In en, this message translates to:
  /// **'Favorites'**
  String get feedFavorites;

  /// No description provided for @feedNewToYou.
  ///
  /// In en, this message translates to:
  /// **'New to You'**
  String get feedNewToYou;

  /// No description provided for @shelfFeeds.
  ///
  /// In en, this message translates to:
  /// **'Feeds'**
  String get shelfFeeds;

  /// No description provided for @shelfCategories.
  ///
  /// In en, this message translates to:
  /// **'Categories'**
  String get shelfCategories;

  /// No description provided for @categoriesClear.
  ///
  /// In en, this message translates to:
  /// **'Clear'**
  String get categoriesClear;

  /// No description provided for @categoriesMixHint.
  ///
  /// In en, this message translates to:
  /// **'Select one or more to mix'**
  String get categoriesMixHint;

  /// No description provided for @shelfInstitutions.
  ///
  /// In en, this message translates to:
  /// **'Museums & Archives'**
  String get shelfInstitutions;

  /// No description provided for @shelfSettings.
  ///
  /// In en, this message translates to:
  /// **'Frame Settings'**
  String get shelfSettings;

  /// No description provided for @shelfAbout.
  ///
  /// In en, this message translates to:
  /// **'About the Commons'**
  String get shelfAbout;

  /// No description provided for @settingsRotation.
  ///
  /// In en, this message translates to:
  /// **'Rotation Interval'**
  String get settingsRotation;

  /// No description provided for @interval60.
  ///
  /// In en, this message translates to:
  /// **'1 minute'**
  String get interval60;

  /// No description provided for @interval90.
  ///
  /// In en, this message translates to:
  /// **'90 seconds'**
  String get interval90;

  /// No description provided for @interval120.
  ///
  /// In en, this message translates to:
  /// **'2 minutes'**
  String get interval120;

  /// No description provided for @interval300.
  ///
  /// In en, this message translates to:
  /// **'5 minutes'**
  String get interval300;

  /// No description provided for @interval900.
  ///
  /// In en, this message translates to:
  /// **'15 minutes'**
  String get interval900;

  /// No description provided for @interval0.
  ///
  /// In en, this message translates to:
  /// **'Paused'**
  String get interval0;

  /// No description provided for @settingsMatStyle.
  ///
  /// In en, this message translates to:
  /// **'Frame & Mat Style'**
  String get settingsMatStyle;

  /// No description provided for @matDarkGallery.
  ///
  /// In en, this message translates to:
  /// **'Dark Gallery Mat'**
  String get matDarkGallery;

  /// No description provided for @matWarmLinen.
  ///
  /// In en, this message translates to:
  /// **'Warm Linen Mat'**
  String get matWarmLinen;

  /// No description provided for @matFullBleed.
  ///
  /// In en, this message translates to:
  /// **'Fill Screen'**
  String get matFullBleed;

  /// No description provided for @settingsAspectFilter.
  ///
  /// In en, this message translates to:
  /// **'Display Fit'**
  String get settingsAspectFilter;

  /// No description provided for @aspectAll.
  ///
  /// In en, this message translates to:
  /// **'All Artworks'**
  String get aspectAll;

  /// No description provided for @aspectWidescreen.
  ///
  /// In en, this message translates to:
  /// **'Full-Screen Only (16:9)'**
  String get aspectWidescreen;

  /// No description provided for @settingsMediaFilter.
  ///
  /// In en, this message translates to:
  /// **'Artwork Type'**
  String get settingsMediaFilter;

  /// No description provided for @mediaAll.
  ///
  /// In en, this message translates to:
  /// **'Paintings & Photos'**
  String get mediaAll;

  /// No description provided for @mediaPainting.
  ///
  /// In en, this message translates to:
  /// **'Paintings & Art'**
  String get mediaPainting;

  /// No description provided for @mediaPhoto.
  ///
  /// In en, this message translates to:
  /// **'Photos & Pictures'**
  String get mediaPhoto;

  /// No description provided for @settingsLocationPill.
  ///
  /// In en, this message translates to:
  /// **'Landscape Location Pill'**
  String get settingsLocationPill;

  /// No description provided for @locationAlways.
  ///
  /// In en, this message translates to:
  /// **'Always on landscapes'**
  String get locationAlways;

  /// No description provided for @locationFade15s.
  ///
  /// In en, this message translates to:
  /// **'Fade after 15s'**
  String get locationFade15s;

  /// No description provided for @locationOff.
  ///
  /// In en, this message translates to:
  /// **'Off'**
  String get locationOff;

  /// No description provided for @settingsLanguage.
  ///
  /// In en, this message translates to:
  /// **'Language'**
  String get settingsLanguage;

  /// No description provided for @languageAuto.
  ///
  /// In en, this message translates to:
  /// **'System Default'**
  String get languageAuto;

  /// No description provided for @languageEn.
  ///
  /// In en, this message translates to:
  /// **'English'**
  String get languageEn;

  /// No description provided for @languageKo.
  ///
  /// In en, this message translates to:
  /// **'한국어'**
  String get languageKo;

  /// No description provided for @settingsResetTaste.
  ///
  /// In en, this message translates to:
  /// **'Reset Taste Profile'**
  String get settingsResetTaste;

  /// No description provided for @settingsResetTasteDesc.
  ///
  /// In en, this message translates to:
  /// **'Clear likes, hidden works, and learned preferences'**
  String get settingsResetTasteDesc;

  /// No description provided for @settingsResetConfirm.
  ///
  /// In en, this message translates to:
  /// **'Reset Now'**
  String get settingsResetConfirm;

  /// No description provided for @placardTitle.
  ///
  /// In en, this message translates to:
  /// **'Artwork Info'**
  String get placardTitle;

  /// No description provided for @placardArtist.
  ///
  /// In en, this message translates to:
  /// **'Artist'**
  String get placardArtist;

  /// No description provided for @placardYear.
  ///
  /// In en, this message translates to:
  /// **'Date'**
  String get placardYear;

  /// No description provided for @placardMedium.
  ///
  /// In en, this message translates to:
  /// **'Medium'**
  String get placardMedium;

  /// No description provided for @placardLocation.
  ///
  /// In en, this message translates to:
  /// **'Depicted Place'**
  String get placardLocation;

  /// No description provided for @placardInstitution.
  ///
  /// In en, this message translates to:
  /// **'Collection'**
  String get placardInstitution;

  /// No description provided for @placardCc0Badge.
  ///
  /// In en, this message translates to:
  /// **'CC0 Public Domain'**
  String get placardCc0Badge;

  /// No description provided for @placardPdBadge.
  ///
  /// In en, this message translates to:
  /// **'Public Domain'**
  String get placardPdBadge;

  /// No description provided for @placardQrHint.
  ///
  /// In en, this message translates to:
  /// **'Scan for original source & credit'**
  String get placardQrHint;

  /// No description provided for @placardOpenSource.
  ///
  /// In en, this message translates to:
  /// **'More Info & Source'**
  String get placardOpenSource;

  /// No description provided for @placardLike.
  ///
  /// In en, this message translates to:
  /// **'Add to Favorites'**
  String get placardLike;

  /// No description provided for @placardLiked.
  ///
  /// In en, this message translates to:
  /// **'In Favorites'**
  String get placardLiked;

  /// No description provided for @placardLessLikeThis.
  ///
  /// In en, this message translates to:
  /// **'Less like this'**
  String get placardLessLikeThis;

  /// No description provided for @placardClose.
  ///
  /// In en, this message translates to:
  /// **'Close'**
  String get placardClose;

  /// No description provided for @hintOkInfo.
  ///
  /// In en, this message translates to:
  /// **'OK: Artwork Info'**
  String get hintOkInfo;

  /// No description provided for @hintDownMenu.
  ///
  /// In en, this message translates to:
  /// **'Down: Collections & Settings'**
  String get hintDownMenu;

  /// No description provided for @hintPrev.
  ///
  /// In en, this message translates to:
  /// **'Previous'**
  String get hintPrev;

  /// No description provided for @hintNext.
  ///
  /// In en, this message translates to:
  /// **'Next'**
  String get hintNext;

  /// No description provided for @toastFavorited.
  ///
  /// In en, this message translates to:
  /// **'Saved to Favorites'**
  String get toastFavorited;

  /// No description provided for @toastUnfavorited.
  ///
  /// In en, this message translates to:
  /// **'Removed from Favorites'**
  String get toastUnfavorited;

  /// No description provided for @toastHidden.
  ///
  /// In en, this message translates to:
  /// **'Hidden from your gallery'**
  String get toastHidden;

  /// No description provided for @toastTasteReset.
  ///
  /// In en, this message translates to:
  /// **'Taste profile reset'**
  String get toastTasteReset;

  /// No description provided for @toastOfflineFallback.
  ///
  /// In en, this message translates to:
  /// **'Showing built-in Commons collection'**
  String get toastOfflineFallback;

  /// No description provided for @emptyFavoritesTitle.
  ///
  /// In en, this message translates to:
  /// **'No Favorites Yet'**
  String get emptyFavoritesTitle;

  /// No description provided for @emptyFavoritesBody.
  ///
  /// In en, this message translates to:
  /// **'Press Up on your remote while viewing any artwork to save it to Favorites.'**
  String get emptyFavoritesBody;

  /// No description provided for @emptyAllHiddenTitle.
  ///
  /// In en, this message translates to:
  /// **'Nothing Left in This View'**
  String get emptyAllHiddenTitle;

  /// No description provided for @emptyAllHiddenBody.
  ///
  /// In en, this message translates to:
  /// **'You have hidden all artworks in this collection. Switch to For You or reset your taste profile to restore them.'**
  String get emptyAllHiddenBody;

  /// No description provided for @emptyNewToYouTitle.
  ///
  /// In en, this message translates to:
  /// **'You Have Seen Everything Here'**
  String get emptyNewToYouTitle;

  /// No description provided for @emptyNewToYouBody.
  ///
  /// In en, this message translates to:
  /// **'Every artwork in this collection has already appeared. Switch to For You to revisit favorites and classics.'**
  String get emptyNewToYouBody;

  /// No description provided for @emptyOfflineTitle.
  ///
  /// In en, this message translates to:
  /// **'Unable to Load Artworks'**
  String get emptyOfflineTitle;

  /// No description provided for @emptyOfflineBody.
  ///
  /// In en, this message translates to:
  /// **'Check your TV\'s internet connection or try again to reload this collection.'**
  String get emptyOfflineBody;

  /// No description provided for @emptyActionForYou.
  ///
  /// In en, this message translates to:
  /// **'Back to For You'**
  String get emptyActionForYou;

  /// No description provided for @emptyActionResetTaste.
  ///
  /// In en, this message translates to:
  /// **'Reset Taste Profile'**
  String get emptyActionResetTaste;

  /// No description provided for @emptyActionRetry.
  ///
  /// In en, this message translates to:
  /// **'Retry'**
  String get emptyActionRetry;

  /// No description provided for @exitDialogTitle.
  ///
  /// In en, this message translates to:
  /// **'Exit Art Commons TV?'**
  String get exitDialogTitle;

  /// No description provided for @exitDialogMessage.
  ///
  /// In en, this message translates to:
  /// **'Your favorites and settings are saved on this TV.'**
  String get exitDialogMessage;

  /// No description provided for @exitDialogConfirm.
  ///
  /// In en, this message translates to:
  /// **'Exit'**
  String get exitDialogConfirm;

  /// No description provided for @exitDialogCancel.
  ///
  /// In en, this message translates to:
  /// **'Keep Viewing'**
  String get exitDialogCancel;

  /// No description provided for @aboutTitle.
  ///
  /// In en, this message translates to:
  /// **'About Art Commons TV'**
  String get aboutTitle;

  /// No description provided for @aboutBody.
  ///
  /// In en, this message translates to:
  /// **'Art Commons TV is a free, ad-free, open-source gallery showcasing open-access and Public Domain art and photography from museums and cultural archives across the world.'**
  String get aboutBody;

  /// No description provided for @aboutLicenseNote.
  ///
  /// In en, this message translates to:
  /// **'All artworks are verified Public Domain, CC0, Creative Commons (CC-BY / CC-BY-SA / CC-BY-NC), or non-commercial museum open access with full credit and source links. Source code is Apache-2.0 licensed.'**
  String get aboutLicenseNote;

  /// No description provided for @aboutPrivacyNote.
  ///
  /// In en, this message translates to:
  /// **'Zero servers, zero accounts, zero tracking. Your preferences stay strictly on this TV.'**
  String get aboutPrivacyNote;

  /// No description provided for @shelfBrowseFeed.
  ///
  /// In en, this message translates to:
  /// **'In This Gallery'**
  String get shelfBrowseFeed;

  /// No description provided for @shelfExhibitions.
  ///
  /// In en, this message translates to:
  /// **'Curated Exhibitions'**
  String get shelfExhibitions;

  /// No description provided for @exhibitionWeeklyBadge.
  ///
  /// In en, this message translates to:
  /// **'Weekly Pick'**
  String get exhibitionWeeklyBadge;

  /// No description provided for @shelfMoods.
  ///
  /// In en, this message translates to:
  /// **'Atmosphere & Mood'**
  String get shelfMoods;

  /// No description provided for @moodWarm.
  ///
  /// In en, this message translates to:
  /// **'Warm & Golden'**
  String get moodWarm;

  /// No description provided for @moodCool.
  ///
  /// In en, this message translates to:
  /// **'Cool & Serene'**
  String get moodCool;

  /// No description provided for @moodMoody.
  ///
  /// In en, this message translates to:
  /// **'Moody & Dramatic'**
  String get moodMoody;

  /// No description provided for @moodBright.
  ///
  /// In en, this message translates to:
  /// **'Bright & Airy'**
  String get moodBright;

  /// No description provided for @matMuseumWhite.
  ///
  /// In en, this message translates to:
  /// **'Museum White Mat'**
  String get matMuseumWhite;

  /// No description provided for @matCharcoalMatte.
  ///
  /// In en, this message translates to:
  /// **'Charcoal Matte'**
  String get matCharcoalMatte;

  /// No description provided for @settingsNightDim.
  ///
  /// In en, this message translates to:
  /// **'Evening Brightness'**
  String get settingsNightDim;

  /// No description provided for @dimOff.
  ///
  /// In en, this message translates to:
  /// **'Full Brightness'**
  String get dimOff;

  /// No description provided for @dim70.
  ///
  /// In en, this message translates to:
  /// **'Soft Dim (70%)'**
  String get dim70;

  /// No description provided for @dim45.
  ///
  /// In en, this message translates to:
  /// **'Night Mode (45%)'**
  String get dim45;

  /// No description provided for @placardMoreByArtist.
  ///
  /// In en, this message translates to:
  /// **'More by This Artist'**
  String get placardMoreByArtist;

  /// No description provided for @placardPin.
  ///
  /// In en, this message translates to:
  /// **'Hold on Wall'**
  String get placardPin;

  /// No description provided for @placardUnpin.
  ///
  /// In en, this message translates to:
  /// **'Resume Rotation'**
  String get placardUnpin;

  /// No description provided for @placardShareCard.
  ///
  /// In en, this message translates to:
  /// **'Artwork Card & Info'**
  String get placardShareCard;

  /// No description provided for @toastPinned.
  ///
  /// In en, this message translates to:
  /// **'Held on wall — rotation paused'**
  String get toastPinned;

  /// No description provided for @toastUnpinned.
  ///
  /// In en, this message translates to:
  /// **'Rotation resumed'**
  String get toastUnpinned;

  /// No description provided for @toastArtistFeed.
  ///
  /// In en, this message translates to:
  /// **'Solo exhibition'**
  String get toastArtistFeed;

  /// No description provided for @exhIconicMasterpieces.
  ///
  /// In en, this message translates to:
  /// **'Iconic Masterpieces'**
  String get exhIconicMasterpieces;

  /// No description provided for @exhEdoRainMist.
  ///
  /// In en, this message translates to:
  /// **'Edo Rain, Mist & Ink'**
  String get exhEdoRainMist;

  /// No description provided for @exhParksGoldenHour.
  ///
  /// In en, this message translates to:
  /// **'Wild Horizons & Golden Hour'**
  String get exhParksGoldenHour;

  /// No description provided for @exhGreatSeascapes.
  ///
  /// In en, this message translates to:
  /// **'Oceans, Harbors & Stormy Seas'**
  String get exhGreatSeascapes;

  /// No description provided for @exhNightCandlelight.
  ///
  /// In en, this message translates to:
  /// **'Nocturnes & Moonlight'**
  String get exhNightCandlelight;

  /// No description provided for @exhQuietDutchInteriors.
  ///
  /// In en, this message translates to:
  /// **'Northern Light & Still Life'**
  String get exhQuietDutchInteriors;

  /// No description provided for @exhBotanicalPlates.
  ///
  /// In en, this message translates to:
  /// **'Botanical Studies & Florals'**
  String get exhBotanicalPlates;

  /// No description provided for @exhSilkRoadMiniatures.
  ///
  /// In en, this message translates to:
  /// **'Silk Road, Persian & South Asian'**
  String get exhSilkRoadMiniatures;

  /// No description provided for @exhSacredArchitecture.
  ///
  /// In en, this message translates to:
  /// **'Grand Cities & Architecture'**
  String get exhSacredArchitecture;

  /// No description provided for @exhImpressionistLight.
  ///
  /// In en, this message translates to:
  /// **'Impressionist Light & Air'**
  String get exhImpressionistLight;

  /// No description provided for @exhGlobalHorizons.
  ///
  /// In en, this message translates to:
  /// **'Americas, Africa & Pacific'**
  String get exhGlobalHorizons;

  /// No description provided for @exhModernAbstraction.
  ///
  /// In en, this message translates to:
  /// **'Abstract, Modern & Geometry'**
  String get exhModernAbstraction;

  /// No description provided for @catLandscapes.
  ///
  /// In en, this message translates to:
  /// **'Landscapes'**
  String get catLandscapes;

  /// No description provided for @catNationalParks.
  ///
  /// In en, this message translates to:
  /// **'National Parks & Wild Nature'**
  String get catNationalParks;

  /// No description provided for @catSeascapes.
  ///
  /// In en, this message translates to:
  /// **'Seascapes & Oceans'**
  String get catSeascapes;

  /// No description provided for @catSkiesSunsets.
  ///
  /// In en, this message translates to:
  /// **'Skies, Clouds & Sunsets'**
  String get catSkiesSunsets;

  /// No description provided for @catNightNocturnes.
  ///
  /// In en, this message translates to:
  /// **'Night & Nocturnes'**
  String get catNightNocturnes;

  /// No description provided for @catImpressionism.
  ///
  /// In en, this message translates to:
  /// **'Impressionism'**
  String get catImpressionism;

  /// No description provided for @catUkiyoE.
  ///
  /// In en, this message translates to:
  /// **'Japanese Woodblock Prints (Ukiyo-e)'**
  String get catUkiyoE;

  /// No description provided for @catEastAsianInk.
  ///
  /// In en, this message translates to:
  /// **'East Asian Ink & Scrolls'**
  String get catEastAsianInk;

  /// No description provided for @catSouthAsian.
  ///
  /// In en, this message translates to:
  /// **'South Asian & Indian Art'**
  String get catSouthAsian;

  /// No description provided for @catIslamicPersian.
  ///
  /// In en, this message translates to:
  /// **'Islamic, Persian & Ottoman Art'**
  String get catIslamicPersian;

  /// No description provided for @catLatinAmerican.
  ///
  /// In en, this message translates to:
  /// **'Latin American Art'**
  String get catLatinAmerican;

  /// No description provided for @catAfricanOceanic.
  ///
  /// In en, this message translates to:
  /// **'African & Oceanic Art'**
  String get catAfricanOceanic;

  /// No description provided for @catDutchMasters.
  ///
  /// In en, this message translates to:
  /// **'Dutch & Flemish Masters'**
  String get catDutchMasters;

  /// No description provided for @catRenaissance.
  ///
  /// In en, this message translates to:
  /// **'Renaissance & Classical'**
  String get catRenaissance;

  /// No description provided for @catArchitecture.
  ///
  /// In en, this message translates to:
  /// **'Architecture & Historic Cities'**
  String get catArchitecture;

  /// No description provided for @catBotanical.
  ///
  /// In en, this message translates to:
  /// **'Botanical & Floral'**
  String get catBotanical;

  /// No description provided for @catWildlife.
  ///
  /// In en, this message translates to:
  /// **'Animals & Wildlife'**
  String get catWildlife;

  /// No description provided for @catStillLife.
  ///
  /// In en, this message translates to:
  /// **'Still Life'**
  String get catStillLife;

  /// No description provided for @catAbstractModern.
  ///
  /// In en, this message translates to:
  /// **'Abstract, Modern & Geometric'**
  String get catAbstractModern;

  /// No description provided for @catPortraits.
  ///
  /// In en, this message translates to:
  /// **'Portraits & Figures'**
  String get catPortraits;

  /// No description provided for @catSpaceCosmos.
  ///
  /// In en, this message translates to:
  /// **'Space & Cosmos'**
  String get catSpaceCosmos;

  /// No description provided for @catPhotography.
  ///
  /// In en, this message translates to:
  /// **'Photography'**
  String get catPhotography;

  /// No description provided for @instMet.
  ///
  /// In en, this message translates to:
  /// **'The Metropolitan Museum of Art'**
  String get instMet;

  /// No description provided for @instAic.
  ///
  /// In en, this message translates to:
  /// **'Art Institute of Chicago'**
  String get instAic;

  /// No description provided for @instCma.
  ///
  /// In en, this message translates to:
  /// **'Cleveland Museum of Art'**
  String get instCma;

  /// No description provided for @instNga.
  ///
  /// In en, this message translates to:
  /// **'National Gallery of Art'**
  String get instNga;

  /// No description provided for @instRijksmuseum.
  ///
  /// In en, this message translates to:
  /// **'Rijksmuseum'**
  String get instRijksmuseum;

  /// No description provided for @instNps.
  ///
  /// In en, this message translates to:
  /// **'U.S. National Park Service'**
  String get instNps;

  /// No description provided for @instLoc.
  ///
  /// In en, this message translates to:
  /// **'Library of Congress'**
  String get instLoc;

  /// No description provided for @instNpmTaipei.
  ///
  /// In en, this message translates to:
  /// **'National Palace Museum (Taipei)'**
  String get instNpmTaipei;

  /// No description provided for @instPalaceBeijing.
  ///
  /// In en, this message translates to:
  /// **'The Palace Museum (Beijing)'**
  String get instPalaceBeijing;

  /// No description provided for @instTnmJapan.
  ///
  /// In en, this message translates to:
  /// **'Tokyo & Kyoto National Museums'**
  String get instTnmJapan;

  /// No description provided for @instNmkKorea.
  ///
  /// In en, this message translates to:
  /// **'National Museum of Korea'**
  String get instNmkKorea;

  /// No description provided for @instNmDelhi.
  ///
  /// In en, this message translates to:
  /// **'National Museum, New Delhi'**
  String get instNmDelhi;

  /// No description provided for @instMiaDoha.
  ///
  /// In en, this message translates to:
  /// **'Museum of Islamic Art & Persian Archives'**
  String get instMiaDoha;

  /// No description provided for @instMunalMexico.
  ///
  /// In en, this message translates to:
  /// **'Museo Nacional de Arte (Mexico)'**
  String get instMunalMexico;

  /// No description provided for @instPinacotecaSp.
  ///
  /// In en, this message translates to:
  /// **'Pinacoteca de São Paulo'**
  String get instPinacotecaSp;

  /// No description provided for @instMnbaArgentina.
  ///
  /// In en, this message translates to:
  /// **'Museo Nacional de Bellas Artes (Argentina)'**
  String get instMnbaArgentina;

  /// No description provided for @instAucklandArt.
  ///
  /// In en, this message translates to:
  /// **'Auckland Art Gallery & Te Papa (NZ)'**
  String get instAucklandArt;

  /// No description provided for @instAfricanCommons.
  ///
  /// In en, this message translates to:
  /// **'African Art & Heritage Collections'**
  String get instAfricanCommons;

  /// No description provided for @instSmkDenmark.
  ///
  /// In en, this message translates to:
  /// **'SMK — National Gallery of Denmark'**
  String get instSmkDenmark;

  /// No description provided for @instVamLondon.
  ///
  /// In en, this message translates to:
  /// **'Victoria and Albert Museum (V&A)'**
  String get instVamLondon;

  /// No description provided for @instWikimediaFeatured.
  ///
  /// In en, this message translates to:
  /// **'Wikimedia Commons Featured Gallery'**
  String get instWikimediaFeatured;

  /// No description provided for @instHarvardArt.
  ///
  /// In en, this message translates to:
  /// **'Harvard Art Museums'**
  String get instHarvardArt;

  /// No description provided for @instSmithsonian.
  ///
  /// In en, this message translates to:
  /// **'Smithsonian Open Access'**
  String get instSmithsonian;

  /// No description provided for @instEuropeana.
  ///
  /// In en, this message translates to:
  /// **'Europeana Cultural Heritage'**
  String get instEuropeana;

  /// No description provided for @instTepapaNz.
  ///
  /// In en, this message translates to:
  /// **'Te Papa Tongarewa (New Zealand)'**
  String get instTepapaNz;

  /// No description provided for @instNasaImages.
  ///
  /// In en, this message translates to:
  /// **'NASA Image & Video Library'**
  String get instNasaImages;

  /// No description provided for @instEsaEso.
  ///
  /// In en, this message translates to:
  /// **'ESA/Webb & ESO Observatory'**
  String get instEsaEso;

  /// No description provided for @instUsgsEarth.
  ///
  /// In en, this message translates to:
  /// **'USGS Earth as Art'**
  String get instUsgsEarth;

  /// No description provided for @instWpPhotos.
  ///
  /// In en, this message translates to:
  /// **'WordPress Photo Directory'**
  String get instWpPhotos;

  /// No description provided for @instWikiLoves.
  ///
  /// In en, this message translates to:
  /// **'Wiki Loves Earth & Monuments'**
  String get instWikiLoves;

  /// No description provided for @instWellcome.
  ///
  /// In en, this message translates to:
  /// **'Wellcome Collection'**
  String get instWellcome;

  /// No description provided for @instJapanSearch.
  ///
  /// In en, this message translates to:
  /// **'Japan Search Cultural Archives'**
  String get instJapanSearch;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['en', 'ko'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'en':
      return AppLocalizationsEn();
    case 'ko':
      return AppLocalizationsKo();
  }

  throw FlutterError(
      'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
      'an issue with the localizations generation tool. Please file an issue '
      'on GitHub with a reproducible sample app and the gen-l10n configuration '
      'that was used.');
}
