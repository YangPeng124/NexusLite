using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using NexusLite.Workflow.Runtime.UI;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;

namespace NexusLite.Workflow.Editor.PrefabBuilder
{
    public static class NexusLitePrefabBuilder
    {
        public static void BuildAll()
        {
            var jsonFiles = Directory.Exists("Assets/Game/UI")
                ? Directory.GetFiles("Assets/Game/UI", "*.ui.json", SearchOption.AllDirectories)
                : new string[0];

            foreach (var jsonFile in jsonFiles)
            {
                BuildPrefab(jsonFile);
            }

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log($"NexusLite prefab build finished. ui_json_count={jsonFiles.Length}");
        }

        private static void BuildPrefab(string jsonPath)
        {
            var spec = Json.ParseObject(File.ReadAllText(jsonPath));
            var prefabName = GetString(spec, "prefab_name");
            if (string.IsNullOrWhiteSpace(prefabName))
            {
                throw new InvalidDataException($"Invalid UI spec: {jsonPath}");
            }

            var moduleId = GetString(spec, "module_id");
            if (string.IsNullOrWhiteSpace(moduleId))
            {
                moduleId = new DirectoryInfo(Path.GetDirectoryName(jsonPath) ?? string.Empty).Name;
            }
            var outputDir = $"Assets/Game/UI/{moduleId}";
            var outputPath = GetString(spec, "target_path");
            if (string.IsNullOrWhiteSpace(outputPath))
            {
                outputPath = $"{outputDir}/{prefabName}.prefab";
            }

            Directory.CreateDirectory(Path.GetDirectoryName(outputPath) ?? outputDir);

            var root = new GameObject(prefabName, typeof(RectTransform), typeof(CanvasGroup));
            ApplyRect(root.GetComponent<RectTransform>(), GetFloatArray(spec, "rect"), "stretch");
            var binding = root.AddComponent<NexusLiteUiBinding>();
            var bindingEntries = new List<NexusLiteUiBinding.Entry>();
            var controller = AddController(root, GetString(spec, "controller_type"));
            if (GetBool(spec, "auto_demo_controller"))
            {
                root.AddComponent<NexusLiteDemoPanelController>();
            }

            foreach (var node in GetObjectList(spec, "nodes"))
            {
                BuildNode(node, root.transform, GetString(node, "name"), bindingEntries);
            }

            foreach (var item in GetObjectList(spec, "bindings"))
            {
                bindingEntries.Add(new NexusLiteUiBinding.Entry
                {
                    field = GetString(item, "field"),
                    path = GetString(item, "path"),
                    type = GetString(item, "type")
                });
            }
            binding.SetEntries(bindingEntries);
            AssignControllerBindings(controller, root.transform, bindingEntries, jsonPath);

            PrefabUtility.SaveAsPrefabAsset(root, outputPath);
            UnityEngine.Object.DestroyImmediate(root);
            Debug.Log($"NexusLite prefab built: {outputPath}");
        }

        private static MonoBehaviour AddController(GameObject root, string controllerTypeName)
        {
            if (string.IsNullOrWhiteSpace(controllerTypeName))
            {
                return null;
            }

            var controllerType = FindType(controllerTypeName);
            if (controllerType == null)
            {
                throw new InvalidDataException($"Controller type not found: {controllerTypeName}");
            }
            if (!typeof(MonoBehaviour).IsAssignableFrom(controllerType))
            {
                throw new InvalidDataException($"Controller type must inherit MonoBehaviour: {controllerTypeName}");
            }
            return root.AddComponent(controllerType) as MonoBehaviour;
        }

        private static Type FindType(string typeName)
        {
            var type = Type.GetType(typeName);
            if (type != null)
            {
                return type;
            }
            foreach (var assembly in AppDomain.CurrentDomain.GetAssemblies())
            {
                type = assembly.GetType(typeName);
                if (type != null)
                {
                    return type;
                }
            }
            return null;
        }

        private static void AssignControllerBindings(
            MonoBehaviour controller,
            Transform root,
            IEnumerable<NexusLiteUiBinding.Entry> entries,
            string jsonPath
        )
        {
            if (controller == null)
            {
                return;
            }

            var controllerType = controller.GetType();
            foreach (var entry in entries)
            {
                if (string.IsNullOrWhiteSpace(entry.field))
                {
                    continue;
                }

                var target = root.Find(entry.path);
                if (target == null)
                {
                    throw new InvalidDataException($"{jsonPath}: binding path not found: {entry.path}");
                }

                var component = ResolveComponent(target.gameObject, entry.type);
                if (component == null)
                {
                    throw new InvalidDataException($"{jsonPath}: binding component not found: {entry.path} ({entry.type})");
                }

                var field = controllerType.GetField(entry.field, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
                if (field == null)
                {
                    throw new InvalidDataException($"{jsonPath}: controller field not found: {controllerType.FullName}.{entry.field}");
                }
                if (!field.FieldType.IsAssignableFrom(component.GetType()))
                {
                    throw new InvalidDataException(
                        $"{jsonPath}: controller field type mismatch: {entry.field} expects {field.FieldType.Name}, got {component.GetType().Name}"
                    );
                }

                field.SetValue(controller, component);
            }
            EditorUtility.SetDirty(controller);
        }

        private static Component ResolveComponent(GameObject go, string typeName)
        {
            switch ((typeName ?? string.Empty).ToLowerInvariant())
            {
                case "button":
                    return go.GetComponent<Button>();
                case "input":
                case "inputfield":
                case "tmp_inputfield":
                case "tmp_input":
                    return go.GetComponent<TMP_InputField>();
                case "text":
                case "tmp_text":
                case "textmeshprougui":
                    return go.GetComponent<TextMeshProUGUI>();
                case "image":
                    return go.GetComponent<Image>();
                default:
                    return go.GetComponent<Component>();
            }
        }

        private static void BuildNode(Dictionary<string, object> node, Transform parent, string path, List<NexusLiteUiBinding.Entry> bindings)
        {
            var name = GetString(node, "name");
            if (string.IsNullOrWhiteSpace(name))
            {
                return;
            }

            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            ApplyRect(go.GetComponent<RectTransform>(), GetFloatArray(node, "rect"), GetString(node, "anchor"));
            AddComponentForNode(go, node);

            var field = GetString(node, "field");
            if (!string.IsNullOrWhiteSpace(field))
            {
                bindings.Add(new NexusLiteUiBinding.Entry
                {
                    field = field,
                    path = path,
                    type = GetString(node, "type")
                });
            }

            foreach (var child in GetObjectList(node, "children"))
            {
                var childName = GetString(child, "name");
                BuildNode(child, go.transform, $"{path}/{childName}", bindings);
            }
        }

        private static void AddComponentForNode(GameObject go, Dictionary<string, object> node)
        {
            switch (GetString(node, "type", "Panel").ToLowerInvariant())
            {
                case "text":
                case "tmp_text":
                    AddText(go, node);
                    break;
                case "button":
                    AddButton(go, node);
                    break;
                case "input":
                case "inputfield":
                case "tmp_inputfield":
                    AddInputField(go, node);
                    break;
                case "image":
                case "panel":
                    AddImage(go, node);
                    break;
                case "scrollview":
                    AddScrollView(go);
                    break;
                case "virtuallist":
                    go.AddComponent<VirtualList>();
                    break;
                case "empty":
                    break;
                default:
                    AddImage(go, node);
                    break;
            }
        }

        private static void AddImage(GameObject go, Dictionary<string, object> node)
        {
            var image = go.AddComponent<Image>();
            image.color = ParseColor(GetString(node, "color"), new Color(1f, 1f, 1f, 0.2f));
            var spritePath = GetString(node, "sprite");
            if (!string.IsNullOrWhiteSpace(spritePath))
            {
                var sprite = AssetDatabase.LoadAssetAtPath<Sprite>(spritePath);
                if (sprite != null)
                {
                    image.sprite = sprite;
                }
            }
        }

        private static void AddText(GameObject go, Dictionary<string, object> node)
        {
            var text = go.AddComponent<TextMeshProUGUI>();
            text.text = GetString(node, "text");
            text.fontSize = GetFloat(node, "font_size", 28f);
            text.alignment = TextAlignmentOptions.Center;
            text.color = ParseColor(GetString(node, "color"), Color.black);
        }

        private static void AddButton(GameObject go, Dictionary<string, object> node)
        {
            var image = go.AddComponent<Image>();
            image.color = ParseColor(GetString(node, "color"), new Color(0.18f, 0.42f, 0.9f, 1f));
            go.AddComponent<Button>();

            var labelText = GetString(node, "text");
            if (!string.IsNullOrEmpty(labelText))
            {
                var label = new GameObject("Label", typeof(RectTransform));
                label.transform.SetParent(go.transform, false);
                ApplyRect(label.GetComponent<RectTransform>(), null, "stretch");
                var text = label.AddComponent<TextMeshProUGUI>();
                text.text = labelText;
                text.fontSize = GetFloat(node, "font_size", 28f);
                text.alignment = TextAlignmentOptions.Center;
                text.color = Color.white;
            }
        }

        private static void AddInputField(GameObject go, Dictionary<string, object> node)
        {
            var image = go.AddComponent<Image>();
            image.color = ParseColor(GetString(node, "color"), Color.white);
            var input = go.AddComponent<TMP_InputField>();

            var textArea = new GameObject("Text Area", typeof(RectTransform), typeof(RectMask2D));
            textArea.transform.SetParent(go.transform, false);
            ApplyRect(textArea.GetComponent<RectTransform>(), new[] { 16f, 0f, -16f, 0f }, "stretch");

            var placeholder = new GameObject("Placeholder", typeof(RectTransform));
            placeholder.transform.SetParent(textArea.transform, false);
            ApplyRect(placeholder.GetComponent<RectTransform>(), null, "stretch");
            var placeholderText = placeholder.AddComponent<TextMeshProUGUI>();
            placeholderText.text = GetString(node, "placeholder");
            placeholderText.fontSize = GetFloat(node, "font_size", 26f);
            placeholderText.color = new Color(0f, 0f, 0f, 0.35f);

            var textGo = new GameObject("Text", typeof(RectTransform));
            textGo.transform.SetParent(textArea.transform, false);
            ApplyRect(textGo.GetComponent<RectTransform>(), null, "stretch");
            var inputText = textGo.AddComponent<TextMeshProUGUI>();
            inputText.text = GetString(node, "text");
            inputText.fontSize = GetFloat(node, "font_size", 26f);
            inputText.color = Color.black;

            input.textViewport = textArea.GetComponent<RectTransform>();
            input.placeholder = placeholderText;
            input.textComponent = inputText;
        }

        private static void AddScrollView(GameObject go)
        {
            go.AddComponent<Image>().color = new Color(1f, 1f, 1f, 0.08f);
            var scroll = go.AddComponent<ScrollRect>();

            var viewport = new GameObject("Viewport", typeof(RectTransform), typeof(Image), typeof(Mask));
            viewport.transform.SetParent(go.transform, false);
            ApplyRect(viewport.GetComponent<RectTransform>(), null, "stretch");
            viewport.GetComponent<Image>().color = new Color(1f, 1f, 1f, 0.05f);
            viewport.GetComponent<Mask>().showMaskGraphic = false;

            var content = new GameObject("Content", typeof(RectTransform));
            content.transform.SetParent(viewport.transform, false);
            ApplyRect(content.GetComponent<RectTransform>(), null, "stretch");

            scroll.viewport = viewport.GetComponent<RectTransform>();
            scroll.content = content.GetComponent<RectTransform>();
        }

        private static void ApplyRect(RectTransform rect, float[] values, string anchor)
        {
            if (anchor == "stretch")
            {
                rect.anchorMin = Vector2.zero;
                rect.anchorMax = Vector2.one;
                rect.offsetMin = Vector2.zero;
                rect.offsetMax = Vector2.zero;
            }
            else
            {
                rect.anchorMin = new Vector2(0.5f, 0.5f);
                rect.anchorMax = new Vector2(0.5f, 0.5f);
                rect.pivot = Vector2.one * 0.5f;
                rect.anchoredPosition = Vector2.zero;
                rect.sizeDelta = new Vector2(640f, 120f);
            }

            if (values == null || values.Length < 4)
            {
                return;
            }

            if (anchor == "stretch")
            {
                rect.offsetMin = new Vector2(values[0], values[1]);
                rect.offsetMax = new Vector2(values[2], values[3]);
            }
            else
            {
                rect.anchoredPosition = new Vector2(values[0], values[1]);
                rect.sizeDelta = new Vector2(values[2], values[3]);
            }
        }

        private static Color ParseColor(string value, Color fallback)
        {
            if (string.IsNullOrWhiteSpace(value))
            {
                return fallback;
            }
            return ColorUtility.TryParseHtmlString(value, out var color) ? color : fallback;
        }

        private static string GetString(Dictionary<string, object> dict, string key, string fallback = "")
        {
            return dict.TryGetValue(key, out var value) && value != null ? value.ToString() : fallback;
        }

        private static float GetFloat(Dictionary<string, object> dict, string key, float fallback)
        {
            if (!dict.TryGetValue(key, out var value) || value == null)
            {
                return fallback;
            }
            return value is double number ? (float)number : float.Parse(value.ToString(), CultureInfo.InvariantCulture);
        }

        private static bool GetBool(Dictionary<string, object> dict, string key)
        {
            return dict.TryGetValue(key, out var value) && value is bool flag && flag;
        }

        private static float[] GetFloatArray(Dictionary<string, object> dict, string key)
        {
            if (!dict.TryGetValue(key, out var value) || !(value is List<object> list))
            {
                return null;
            }
            var result = new float[list.Count];
            for (var i = 0; i < list.Count; i++)
            {
                result[i] = Convert.ToSingle(list[i], CultureInfo.InvariantCulture);
            }
            return result;
        }

        private static IEnumerable<Dictionary<string, object>> GetObjectList(Dictionary<string, object> dict, string key)
        {
            if (!dict.TryGetValue(key, out var value) || !(value is List<object> list))
            {
                yield break;
            }
            foreach (var item in list)
            {
                if (item is Dictionary<string, object> obj)
                {
                    yield return obj;
                }
            }
        }

        private static class Json
        {
            public static Dictionary<string, object> ParseObject(string text)
            {
                var parser = new Parser(text);
                return parser.ParseValue() as Dictionary<string, object>;
            }

            private class Parser
            {
                private readonly string text;
                private int index;

                public Parser(string text)
                {
                    this.text = text;
                }

                public object ParseValue()
                {
                    SkipWhitespace();
                    if (index >= text.Length)
                    {
                        return null;
                    }
                    var c = text[index];
                    if (c == '{') return ParseObject();
                    if (c == '[') return ParseArray();
                    if (c == '"') return ParseString();
                    if (char.IsDigit(c) || c == '-') return ParseNumber();
                    if (Match("true")) return true;
                    if (Match("false")) return false;
                    if (Match("null")) return null;
                    throw new FormatException($"Unexpected JSON token at {index}: {c}");
                }

                private Dictionary<string, object> ParseObject()
                {
                    var result = new Dictionary<string, object>();
                    index++;
                    SkipWhitespace();
                    while (index < text.Length && text[index] != '}')
                    {
                        var key = ParseString();
                        SkipWhitespace();
                        Expect(':');
                        result[key] = ParseValue();
                        SkipWhitespace();
                        if (index < text.Length && text[index] == ',')
                        {
                            index++;
                            SkipWhitespace();
                        }
                    }
                    Expect('}');
                    return result;
                }

                private List<object> ParseArray()
                {
                    var result = new List<object>();
                    index++;
                    SkipWhitespace();
                    while (index < text.Length && text[index] != ']')
                    {
                        result.Add(ParseValue());
                        SkipWhitespace();
                        if (index < text.Length && text[index] == ',')
                        {
                            index++;
                            SkipWhitespace();
                        }
                    }
                    Expect(']');
                    return result;
                }

                private string ParseString()
                {
                    Expect('"');
                    var start = index;
                    while (index < text.Length && text[index] != '"')
                    {
                        if (text[index] == '\\')
                        {
                            break;
                        }
                        index++;
                    }
                    if (index < text.Length && text[index] == '"')
                    {
                        var value = text.Substring(start, index - start);
                        index++;
                        return value;
                    }
                    return ParseEscapedString(start);
                }

                private string ParseEscapedString(int start)
                {
                    var value = text.Substring(start, index - start);
                    while (index < text.Length)
                    {
                        var c = text[index++];
                        if (c == '"')
                        {
                            return value;
                        }
                        if (c == '\\' && index < text.Length)
                        {
                            var escaped = text[index++];
                            value += escaped == 'n' ? "\n" : escaped.ToString();
                        }
                        else
                        {
                            value += c;
                        }
                    }
                    throw new FormatException("Unterminated JSON string");
                }

                private double ParseNumber()
                {
                    var start = index;
                    while (index < text.Length && "-+.eE0123456789".IndexOf(text[index]) >= 0)
                    {
                        index++;
                    }
                    return double.Parse(text.Substring(start, index - start), CultureInfo.InvariantCulture);
                }

                private bool Match(string token)
                {
                    if (index + token.Length > text.Length)
                    {
                        return false;
                    }
                    if (string.Compare(text, index, token, 0, token.Length, StringComparison.Ordinal) != 0)
                    {
                        return false;
                    }
                    index += token.Length;
                    return true;
                }

                private void Expect(char expected)
                {
                    SkipWhitespace();
                    if (index >= text.Length || text[index] != expected)
                    {
                        throw new FormatException($"Expected '{expected}' at {index}");
                    }
                    index++;
                }

                private void SkipWhitespace()
                {
                    while (index < text.Length && char.IsWhiteSpace(text[index]))
                    {
                        index++;
                    }
                }
            }
        }
    }
}
