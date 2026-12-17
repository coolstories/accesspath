/* @license GPL-2.0-or-later https://www.drupal.org/licensing/faq */
(function($,Drupal){"use strict";Drupal.behaviors.ssaSearch={attach:function(context,settings){$('#ssa-search-block-form',context).submit(function(){window.dataLayer.push({'event_category':'click','event_name':'begin_search_results','click_type':'cta','link_text':'search','event':'click'});return true;});}};})(jQuery,Drupal);;
