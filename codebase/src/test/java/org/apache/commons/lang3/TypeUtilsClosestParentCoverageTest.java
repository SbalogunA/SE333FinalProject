// Sodiq Balogun
package org.apache.commons.lang3;


import org.apache.commons.lang3.reflect.TypeUtils;
import org.junit.Test;

import java.lang.reflect.ParameterizedType;
import java.lang.reflect.Type;
import java.lang.reflect.TypeVariable;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import static org.junit.Assert.*;

/** Added for extra coverage */

public class TypeUtilsClosestParentCoverageTest {

    // ----- Interface chain: ListLike<T> <- Seq<T> <- StringSeq -----
    interface ListLike<T> {}
    interface Seq<T> extends ListLike<T> {}
    static class StringSeq implements Seq<String> {}

    // ----- Class chain that captures a parameterized superclass -----
    static class StringArrayList extends ArrayList<String> { private static final long serialVersionUID = 1L; }

    @Test
    public void classToInterface_chain_usesClosestInterfaceAndMapsTypeVars() {
        // This exercises internal closest-parent search among interfaces.
        Map<TypeVariable<?>, Type> args =
                TypeUtils.getTypeArguments(StringSeq.class, ListLike.class);
        assertNotNull("mapping should exist", args);
        assertEquals("T should map to String via Seq<String> ? ListLike<T>",
                String.class, args.values().iterator().next());
    }

    @Test
    public void subclassToSuperclass_parameterized_walksUpAndResolvesArg() {
        // Capture the parameterized superclass of StringArrayList
        Type superType = StringArrayList.class.getGenericSuperclass();
        assertTrue(superType instanceof ParameterizedType);

        // Ask for type arguments as seen at the level of List.class
        Map<TypeVariable<?>, Type> args =
                TypeUtils.getTypeArguments((ParameterizedType) superType, List.class);
        assertNotNull(args);

        // List<E> should resolve to E -> String
        TypeVariable<? extends Class<?>>[] params = List.class.getTypeParameters();
        assertEquals(String.class, args.get(params[0]));
    }

    @Test
    public void determineTypeArguments_fromImplClassToParameterizedSuper() {
        // Same scenario but via determineTypeArguments(Class, ParameterizedType)
        Type superType = StringArrayList.class.getGenericSuperclass(); // ArrayList<String>
        Map<TypeVariable<?>, Type> mapping =
                TypeUtils.determineTypeArguments(ArrayList.class, (ParameterizedType) superType);
        assertNotNull(mapping);
        TypeVariable<?> e = ArrayList.class.getTypeParameters()[0]; // E
        assertEquals(String.class, mapping.get(e));
    }
}