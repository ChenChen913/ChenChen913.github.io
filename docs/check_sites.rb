# frozen_string_literal: true

# Run after the two Jekyll builds, before html-proofer and artifact upload.
require "json"
require "nokogiri"
require "yaml"

base = YAML.safe_load_file("_config.yml")
sites = { "_site" => base, "_site_cf" => base.merge(YAML.safe_load_file("_config.cloudflare.yml")) }

sites.each do |dir, config|
  host = config.fetch("url")
  en = config.fetch("english_path")
  cf = dir == "_site_cf"
  raise "#{dir}: misplaced _headers" unless File.file?("#{dir}/_headers") == cf
  (config.fetch("exclude") + [".github", ".git"]).each do |path|
    raise "#{dir}: published #{path}" if File.exist?(File.join(dir, path))
  end

  # Jekyll Sitemap uses the physical file name. Pages serves it at /en.
  sitemap = "#{dir}/sitemap.xml"
  xml = File.read(sitemap)
  patched = xml.gsub("<loc>#{host}/en.html</loc>", "<loc>#{host}#{en}</loc>")
  File.write(sitemap, patched) if patched != xml
  urls = Nokogiri::XML(patched) { |options| options.strict.nonet }.remove_namespaces!.xpath("//loc").map(&:text)
  raise "#{dir}: sitemap host" unless urls.all? { |url| url.start_with?("#{host}/") }
  raise "#{dir}: redirected sitemap entry" if cf && urls.include?("#{host}/en.html")
  raise "#{dir}: robots.txt" unless File.read("#{dir}/robots.txt").include?("Sitemap: #{host}/sitemap.xml")

  { "index.html" => "/", "en.html" => en }.each do |file, route|
    html = Nokogiri::HTML5(File.read("#{dir}/#{file}"))
    expected = host + route
    raise "#{dir}: sitemap misses #{route}" unless urls.include?(expected)
    raise "#{dir}: canonical" unless html.at_css('link[rel="canonical"]')["href"] == expected
    raise "#{dir}: og:url" unless html.at_css('meta[property="og:url"]')["content"] == expected
    raise "#{dir}: alternate" unless html.at_css('link[hreflang="en"]')["href"] == host + en
    raise "#{dir}: language switch" unless html.at_css("#lang-switch")["href"] == (route == "/" ? en : "/")
    anchors = html.css("#nav-links a").map { |a| a["href"] }
    sections = html.css("main > header, main > section").map { |s| "##{s['id']}" }
    raise "#{dir}: navigation order" unless anchors == sections
  end
  Dir.glob("#{dir}/**/*.html").each do |file|
    doc = Nokogiri::HTML5(File.read(file))
    doc.css('script[type="application/ld+json"]').each { |script| JSON.parse(script.content) }
    next unless (canonical = doc.at_css('link[rel="canonical"]'))

    raise "#{file}: wrong host" unless canonical["href"].start_with?("#{host}/")
  end
  assets = %w[style.css script.js assets/avatar.jpg assets/pdfjs/pdf.min.mjs assets/pdfjs/pdf.worker.min.mjs]
  assets.concat(Dir.glob("assets/publications/*.pdf"))
  assets.each do |path|
    raise "#{dir}: asset mismatch #{path}" unless File.binread("#{dir}/#{path}") == File.binread(path)
  end
  puts "#{dir}: #{urls.length} sitemap URLs, #{assets.length} assets, metadata and output boundaries OK"
end
