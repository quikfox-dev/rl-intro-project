<?php
/**
 * Rebuilds the "Return to Real" landing page on any WordPress site.
 *
 * Needs these active first: Elementor, the Hello Elementor theme and GTM4WP.
 * Run it with WP-CLI from the site's folder:
 *
 *     wp eval-file scripts/setup_wordpress.php
 *
 * It downloads the cover image, the Chapter 1 PDF and the Elementor template
 * from this repo on GitHub, so nothing has to be uploaded by hand.
 * Running it again updates the same page and reuses the same media.
 */

if (!defined('ABSPATH')) {
    exit;
}

require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/image.php';

const RL_RAW = 'https://raw.githubusercontent.com/quikfox-dev/rl-intro-project/main/';
const RL_TEMPLATE_COVER = 'https://rl-intro-project.s3-tastewp.com/wp-content/uploads/2026/12/hero-cover.png';
const RL_GTM_ID = 'GTM-NVQ9P6XB';

/** Returns the attachment ID for a repo file, importing it only once. */
function rl_media(string $path, string $title): int
{
    $existing = get_posts([
        'post_type'   => 'attachment',
        'post_status' => 'inherit',
        'numberposts' => 1,
        'fields'      => 'ids',
        'meta_query'  => [[
            'key'     => '_wp_attached_file',
            'value'   => pathinfo($path, PATHINFO_FILENAME),
            'compare' => 'LIKE',
        ]],
    ]);
    if ($existing) {
        return (int) $existing[0];
    }

    $tmp = download_url(RL_RAW . $path);
    if (is_wp_error($tmp)) {
        WP_CLI::error("Could not download $path: " . $tmp->get_error_message());
    }
    $id = media_handle_sideload(['name' => basename($path), 'tmp_name' => $tmp], 0, $title);
    if (is_wp_error($id)) {
        WP_CLI::error("Could not import $path: " . $id->get_error_message());
    }
    return (int) $id;
}

/** Points every image setting that uses $url at attachment $id. */
function rl_fix_image_ids(array $elements, string $url, int $id): array
{
    foreach ($elements as &$el) {
        if (isset($el['settings']['image']['url']) && $el['settings']['image']['url'] === $url) {
            $el['settings']['image']['id'] = $id;
        }
        if (!empty($el['elements'])) {
            $el['elements'] = rl_fix_image_ids($el['elements'], $url, $id);
        }
    }
    return $elements;
}

// 1. Media
$cover_id = rl_media('assets/images/hero-cover.png', 'Return to Real cover');
update_post_meta($cover_id, '_wp_attachment_image_alt', 'Return to Real book cover');
$pdf_id = rl_media('assets/pdfs/chapter-1-free.pdf', 'Return to Real - Chapter 1 (free)');
$cover_url = wp_get_attachment_url($cover_id);

// 2. Elementor template, with the cover pointing at this site's copy
$response = wp_remote_get(RL_RAW . 'wordpress/elementor-landing-hero.json', ['timeout' => 30]);
$template = json_decode(wp_remote_retrieve_body($response), true);
if (empty($template['content'])) {
    WP_CLI::error('Could not read the Elementor template from GitHub.');
}
$content = json_decode(str_replace(
    wp_json_encode(RL_TEMPLATE_COVER),
    wp_json_encode($cover_url),
    wp_json_encode($template['content'])
), true);
$content = rl_fix_image_ids($content, $cover_url, $cover_id);

// 3. The page itself
$page = get_page_by_path('return-to-real');
$page_id = $page ? $page->ID : wp_insert_post([
    'post_type'   => 'page',
    'post_title'  => 'Return to Real',
    'post_name'   => 'return-to-real',
    'post_status' => 'publish',
]);
if ($page) {
    wp_update_post(['ID' => $page_id, 'post_status' => 'publish']);
}
update_post_meta($page_id, '_elementor_edit_mode', 'builder');
update_post_meta($page_id, '_elementor_template_type', 'wp-page');
update_post_meta($page_id, '_wp_page_template', $template['page_settings']['template'] ?? 'elementor_canvas');
update_post_meta($page_id, '_elementor_page_settings', $template['page_settings'] ?? []);
update_post_meta($page_id, '_elementor_data', wp_slash(wp_json_encode($content)));
if (defined('ELEMENTOR_VERSION')) {
    update_post_meta($page_id, '_elementor_version', ELEMENTOR_VERSION);
}

// 4. Site settings: the landing page is the homepage, clean URLs
update_option('show_on_front', 'page');
update_option('page_on_front', $page_id);
update_option('blogdescription', 'A demo book-launch funnel');
update_option('permalink_structure', '/%postname%/');
flush_rewrite_rules();

// 5. Google Tag Manager through GTM4WP
$gtm = get_option('gtm4wp-options');
$gtm = is_array($gtm) ? $gtm : [];
$gtm['gtm-code'] = RL_GTM_ID;
update_option('gtm4wp-options', $gtm);

// 6. Rebuild Elementor's CSS for the new page
if (class_exists('\Elementor\Plugin')) {
    \Elementor\Plugin::$instance->files_manager->clear_cache();
}

WP_CLI::success(sprintf(
    'Page %d is the homepage. Cover: %s. Chapter 1 PDF: %s. GTM: %s.',
    $page_id,
    $cover_url,
    wp_get_attachment_url($pdf_id),
    RL_GTM_ID
));
