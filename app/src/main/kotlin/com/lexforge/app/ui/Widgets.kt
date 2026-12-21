package com.lexforge.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.lexforge.model.Entry

@Composable
fun Tag(text: String) {
    Text(
        text = text,
        fontSize = 10.5.sp,
        color = MaterialTheme.colorScheme.primary,
        modifier = Modifier
            .background(MaterialTheme.colorScheme.primaryContainer, RoundedCornerShape(5.dp))
            .padding(horizontal = 6.dp, vertical = 2.dp),
    )
}

/**
 * 等级码 → 中文标签。顺序即难度/类别顺序，与 tools/wordlists.py 的 LEVEL_LABELS 一致。
 * 后面的小写项是旧包的兼容映射，取到新包后不会再出现。
 */
private val LEVEL_ORDER = listOf(
    "phrase" to "短语",
    "tech" to "技术",
    "L1" to "核心",
    "JHS" to "初中",
    "SHS" to "高中",
    "CET4" to "四级",
    "CET6" to "六级",
    "TEM4" to "专四",
    "TEM8" to "专八",
    "KY" to "考研",
    "TOEFL" to "托福",
    "IELTS" to "雅思",
    "EXAM_PHRASE" to "考纲词组",
    "cet4" to "CET4", "cet6" to "CET6", "ky" to "考研",
    "toefl" to "托福", "ielts" to "雅思", "gre" to "GRE",
)

/** 该词真实所属的等级标签（来自考试词表，多标签不合并、不取最高级） */
fun levelLabels(entry: Entry): List<String> {
    val set = entry.levels.toSet()
    return LEVEL_ORDER.filter { it.first in set }.map { it.second }
}

/** 全部等级都显示，放不下自动换行——「准确」优先于「省地方」 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun LevelTags(entry: Entry, max: Int = Int.MAX_VALUE) {
    val tags = levelLabels(entry)
    val shown = if (tags.size > max) tags.take(max) + "+${tags.size - max}" else tags
    FlowRow(
        horizontalArrangement = Arrangement.spacedBy(6.dp),
        verticalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        for (t in shown) Tag(t)
    }
}

fun tagLabel(tag: String): String = when (tag) {
    "tech" -> "技术"
    "net" -> "网络"
    "math" -> "数学"
    "med" -> "医学"
    "rare" -> "罕用"
    else -> tag
}

/** 带右侧动作的分区标题，如「相关短语 80   全部 →」 */
@Composable
fun SectionTitle(text: String, action: String? = null, onAction: (() -> Unit)? = null) {
    Row(
        Modifier
            .fillMaxWidth()
            .padding(top = 20.dp, bottom = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            text,
            style = MaterialTheme.typography.bodySmall,
            fontWeight = FontWeight.Medium,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        Spacer(Modifier.width(8.dp))
        if (action != null && onAction != null) {
            Text(
                action,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.primary,
                modifier = Modifier
                    .clickable { onAction() }
                    .padding(vertical = 2.dp, horizontal = 4.dp),
            )
        }
    }
}

/** 一条短语行：短语 + 释义，可点击跳转 */
@Composable
fun PhraseRow(headword: String, brief: String, onClick: () -> Unit) {
    Column(
        Modifier
            .fillMaxWidth()
            .clickable { onClick() }
            .padding(vertical = 8.dp)
    ) {
        Text(
            headword,
            style = MaterialTheme.typography.titleMedium,
            fontWeight = FontWeight.Medium,
        )
        if (brief.isNotEmpty()) {
            Text(
                brief,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
        HorizontalDivider(
            modifier = Modifier.padding(top = 8.dp),
            color = MaterialTheme.colorScheme.outlineVariant,
        )
    }
}
